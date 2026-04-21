"""Centralised configuration — all tunables in one place."""
from __future__ import annotations

import os

# Binance Futures Testnet base URL
BASE_URL: str = os.environ.get(
    "BINANCE_BASE_URL", "https://testnet.binancefuture.com"
)

# HTTP request timeout in seconds
REQUEST_TIMEOUT: int = int(os.environ.get("REQUEST_TIMEOUT", "10"))

# Retry settings for transient HTTP errors
MAX_RETRIES: int = int(os.environ.get("MAX_RETRIES", "3"))
BACKOFF_FACTOR: float = float(os.environ.get("BACKOFF_FACTOR", "0.5"))

# Logging
LOG_LEVEL: str = os.environ.get("LOG_LEVEL", "INFO")
LOG_DIR: str = os.environ.get("LOG_DIR", "logs")
