"""Unit tests for BinanceClient — all HTTP calls are mocked."""
import pytest
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from unittest.mock import MagicMock, patch
from bot.client import BinanceAPIError, BinanceClient, RateLimitError


@pytest.fixture
def client():
    return BinanceClient(api_key="test_key", api_secret="test_secret")


def _mock_response(json_data: dict, status_code: int = 200):
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = json_data
    resp.text = str(json_data)
    resp.headers = {}
    return resp


class TestSign:
    def test_signature_added(self, client):
        params = {"symbol": "BTCUSDT", "timestamp": 1000}
        signed = client._sign(params)
        assert "signature" in signed
        assert len(signed["signature"]) == 64  # sha256 hex = 64 chars


class TestRequest:
    def test_successful_order(self, client):
        payload = {"orderId": 123, "status": "FILLED", "code": 200}
        with patch.object(client.session, "request", return_value=_mock_response(payload)):
            result = client.new_order(symbol="BTCUSDT", side="BUY", type="MARKET", quantity=0.001)
        assert result["orderId"] == 123

    def test_api_error_raises(self, client):
        payload = {"code": -1121, "msg": "Invalid symbol."}
        with patch.object(client.session, "request", return_value=_mock_response(payload)):
            with pytest.raises(BinanceAPIError) as exc_info:
                client.new_order(symbol="INVALID", side="BUY", type="MARKET", quantity=0.001)
        assert exc_info.value.code == -1121

    def test_rate_limit_raises(self, client):
        resp = _mock_response({}, status_code=429)
        resp.headers = {"Retry-After": "30"}
        with patch.object(client.session, "request", return_value=resp):
            with pytest.raises(RateLimitError):
                client.new_order(symbol="BTCUSDT", side="BUY", type="MARKET", quantity=0.001)

    def test_connection_error_raises(self, client):
        import requests
        with patch.object(client.session, "request", side_effect=requests.exceptions.ConnectionError("down")):
            with pytest.raises(ConnectionError):
                client.new_order(symbol="BTCUSDT", side="BUY", type="MARKET", quantity=0.001)

    def test_timeout_raises(self, client):
        import requests
        with patch.object(client.session, "request", side_effect=requests.exceptions.Timeout()):
            with pytest.raises(TimeoutError):
                client.new_order(symbol="BTCUSDT", side="BUY", type="MARKET", quantity=0.001)

    def test_secret_masked_in_logs(self, client):
        masked = client._safe_params_for_log({"signature": "abcdef1234567890"})
        assert masked["signature"] != "abcdef1234567890"
        assert "****" in masked["signature"]

    def test_non_signature_params_not_masked(self, client):
        params = {"symbol": "BTCUSDT", "quantity": 0.001}
        masked = client._safe_params_for_log(params)
        assert masked["symbol"] == "BTCUSDT"
        assert masked["quantity"] == 0.001

    def test_ip_ban_418_raises_rate_limit(self, client):
        resp = _mock_response({}, status_code=418)
        resp.headers = {"Retry-After": "60"}
        with patch.object(client.session, "request", return_value=resp):
            with pytest.raises(RateLimitError):
                client.new_order(symbol="BTCUSDT", side="BUY", type="MARKET", quantity=0.001)

    def test_get_order(self, client):
        payload = {"orderId": 999, "status": "FILLED"}
        with patch.object(client.session, "request", return_value=_mock_response(payload)):
            result = client.get_order("BTCUSDT", 999)
        assert result["orderId"] == 999

    def test_get_exchange_info(self, client):
        payload = {"timezone": "UTC", "serverTime": 1234567890}
        with patch.object(client.session, "request", return_value=_mock_response(payload)):
            result = client.get_exchange_info()
        assert result["timezone"] == "UTC"

    def test_idempotency_key_injected_on_post(self, client):
        payload = {"orderId": 1, "status": "NEW", "code": 200}
        with patch.object(client.session, "request", return_value=_mock_response(payload)) as mock_req:
            client.new_order(symbol="BTCUSDT", side="BUY", type="MARKET", quantity=0.001)
            call_params = mock_req.call_args[1]["params"]
            assert "newClientOrderId" in call_params
            assert call_params["newClientOrderId"].startswith("bot_")

    def test_signature_deterministic_for_same_input(self, client):
        p1 = client._sign({"symbol": "BTCUSDT", "timestamp": 9999})
        sig1 = p1.pop("signature")
        p2 = client._sign({"symbol": "BTCUSDT", "timestamp": 9999})
        sig2 = p2.pop("signature")
        assert sig1 == sig2
