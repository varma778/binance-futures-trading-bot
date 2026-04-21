"""Low-level Binance Futures Testnet REST client."""
from __future__ import annotations

import hashlib
import hmac
import time
import uuid
from typing import Any
from urllib.parse import urlencode

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from . import config
from .logging_config import setup_logging

BASE_URL = config.BASE_URL
DEFAULT_TIMEOUT = config.REQUEST_TIMEOUT
MAX_RETRIES = config.MAX_RETRIES
BACKOFF_FACTOR = config.BACKOFF_FACTOR

logger = setup_logging()

# Binance error codes that are safe to retry (server-side transient errors)
_RETRYABLE_API_CODES = {-1000, -1001, -1007, -1008}


class BinanceAPIError(Exception):
    """Raised when the Binance API returns an error response."""

    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(f"Binance API error {code}: {message}")


class RateLimitError(BinanceAPIError):
    """Raised on HTTP 429 / 418 (rate-limited or IP banned)."""


def _build_session() -> requests.Session:
    """Return a session with automatic retry on transient HTTP errors."""
    session = requests.Session()
    retry = Retry(
        total=MAX_RETRIES,
        backoff_factor=BACKOFF_FACTOR,
        status_forcelist=[500, 502, 503, 504],
        allowed_methods=["GET", "POST", "DELETE"],
        raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


def _mask(value: str, visible: int = 4) -> str:
    """Mask a sensitive string, showing only the last `visible` chars."""
    if not value or len(value) <= visible:
        return "***"
    return f"{'*' * (len(value) - visible)}{value[-visible:]}"


class BinanceClient:
    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = BASE_URL,
        timeout: int = DEFAULT_TIMEOUT,
    ):
        self._api_key = api_key
        self._api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = _build_session()
        self.session.headers.update({"X-MBX-APIKEY": self._api_key})

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _sign(self, params: dict) -> dict:
        query = urlencode(params)
        signature = hmac.new(
            self._api_secret.encode("utf-8"),
            query.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _safe_params_for_log(self, params: dict) -> dict:
        """Return a copy of params with sensitive fields masked."""
        masked = dict(params)
        if "signature" in masked:
            masked["signature"] = _mask(masked["signature"])
        return masked

    def _request(
        self,
        method: str,
        endpoint: str,
        params: dict | None = None,
        signed: bool = False,
    ) -> Any:
        url = f"{self.base_url}{endpoint}"
        params = dict(params or {})

        if signed:
            params["timestamp"] = int(time.time() * 1000)
            # Idempotency: attach a unique client order id if not already set
            if "newClientOrderId" not in params and method.upper() == "POST":
                params["newClientOrderId"] = f"bot_{uuid.uuid4().hex[:16]}"
            params = self._sign(params)

        logger.debug(
            "REQUEST  %s %s | params=%s",
            method.upper(),
            url,
            self._safe_params_for_log(params),
        )

        try:
            resp = self.session.request(
                method, url, params=params, timeout=self.timeout
            )
        except requests.exceptions.ConnectionError as exc:
            logger.error("Network error contacting %s: %s", url, exc)
            raise ConnectionError(f"Could not reach Binance API: {exc}") from exc
        except requests.exceptions.Timeout as exc:
            logger.error("Request to %s timed out after %ss", url, self.timeout)
            raise TimeoutError("Binance API request timed out.") from exc

        logger.debug(
            "RESPONSE %s %s | body=%s",
            resp.status_code,
            url,
            resp.text[:500],
        )

        # Rate-limit guard
        if resp.status_code in (429, 418):
            retry_after = resp.headers.get("Retry-After", "unknown")
            logger.error(
                "Rate limited (HTTP %s). Retry-After: %s", resp.status_code, retry_after
            )
            raise RateLimitError(
                resp.status_code,
                f"Rate limited. Retry after {retry_after}s.",
            )

        data = resp.json()

        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            logger.error(
                "API error: code=%s msg=%s", data.get("code"), data.get("msg")
            )
            raise BinanceAPIError(data["code"], data.get("msg", "Unknown error"))

        return data

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_exchange_info(self) -> dict:
        return self._request("GET", "/fapi/v1/exchangeInfo")

    def new_order(self, **params) -> dict:
        """Place a new futures order. All params are passed directly."""
        return self._request("POST", "/fapi/v1/order", params=params, signed=True)

    def get_order(self, symbol: str, order_id: int) -> dict:
        return self._request(
            "GET",
            "/fapi/v1/order",
            params={"symbol": symbol, "orderId": order_id},
            signed=True,
        )
