"""Unit tests for OrderManager and OrderResult."""
import pytest
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from unittest.mock import MagicMock, patch
from bot.client import BinanceAPIError
from bot.orders import OrderManager, OrderResult, _parse_result
from bot.validators import ValidationError


# ── fixtures ────────────────────────────────────────────────────────────────

def _make_manager(raw_response: dict) -> OrderManager:
    """Return an OrderManager whose client always returns raw_response."""
    client = MagicMock()
    client.new_order.return_value = raw_response
    return OrderManager(client)


FILLED_MARKET = {
    "orderId": 111,
    "symbol": "BTCUSDT",
    "side": "BUY",
    "type": "MARKET",
    "status": "FILLED",
    "origQty": "0.001",
    "executedQty": "0.001",
    "avgPrice": "84000.00",
}

NEW_LIMIT = {
    "orderId": 222,
    "symbol": "BTCUSDT",
    "side": "SELL",
    "type": "LIMIT",
    "status": "NEW",
    "origQty": "0.001",
    "executedQty": "0",
    "avgPrice": "0",
    "price": "87000",
}

NEW_STOP_MARKET = {
    "orderId": 333,
    "symbol": "ETHUSDT",
    "side": "BUY",
    "type": "STOP_MARKET",
    "status": "NEW",
    "origQty": "0.01",
    "executedQty": "0",
    "avgPrice": "0",
    "stopPrice": "3200",
}

NEW_STOP_LIMIT = {
    "orderId": 444,
    "symbol": "ETHUSDT",
    "side": "SELL",
    "type": "STOP",
    "status": "NEW",
    "origQty": "0.01",
    "executedQty": "0",
    "price": "3100",
    "stopPrice": "3150",
}


# ── _parse_result ────────────────────────────────────────────────────────────

class TestParseResult:
    def test_market_filled(self):
        r = _parse_result(FILLED_MARKET)
        assert r.order_id == 111
        assert r.symbol == "BTCUSDT"
        assert r.side == "BUY"
        assert r.order_type == "MARKET"
        assert r.status == "FILLED"
        assert r.orig_qty == "0.001"
        assert r.executed_qty == "0.001"
        assert r.avg_price == "84000.00"

    def test_avg_price_falls_back_to_price(self):
        """When avgPrice is absent, should fall back to price field."""
        raw = {"orderId": 1, "avgPrice": None, "price": "87000"}
        # avgPrice key present but None — dict.get returns None, then falls back
        raw_no_avg = {"orderId": 1, "price": "87000"}
        r = _parse_result(raw_no_avg)
        assert r.avg_price == "87000"

    def test_missing_fields_use_defaults(self):
        r = _parse_result({})
        assert r.order_id == 0
        assert r.symbol == ""
        assert r.orig_qty == "0"
        assert r.avg_price == "0"

    def test_raw_stored(self):
        r = _parse_result(FILLED_MARKET)
        assert r.raw is FILLED_MARKET


# ── OrderResult.summary ──────────────────────────────────────────────────────

class TestOrderResultSummary:
    def test_summary_contains_key_fields(self):
        r = _parse_result(FILLED_MARKET)
        s = r.summary()
        assert "111" in s          # order_id
        assert "BTCUSDT" in s
        assert "BUY" in s
        assert "MARKET" in s
        assert "FILLED" in s
        assert "84000.00" in s

    def test_summary_is_multiline(self):
        r = _parse_result(FILLED_MARKET)
        assert r.summary().count("\n") >= 5


# ── OrderManager.place_order ─────────────────────────────────────────────────

class TestPlaceMarketOrder:
    def test_returns_order_result(self):
        mgr = _make_manager(FILLED_MARKET)
        result = mgr.place_order("BTCUSDT", "BUY", "MARKET", 0.001)
        assert isinstance(result, OrderResult)
        assert result.order_id == 111
        assert result.status == "FILLED"

    def test_client_called_with_correct_params(self):
        mgr = _make_manager(FILLED_MARKET)
        mgr.place_order("btcusdt", "buy", "market", "0.001")
        call_kwargs = mgr.client.new_order.call_args[1]
        assert call_kwargs["symbol"] == "BTCUSDT"
        assert call_kwargs["side"] == "BUY"
        assert call_kwargs["type"] == "MARKET"
        assert call_kwargs["quantity"] == 0.001
        # price and timeInForce must NOT be sent for MARKET
        assert "price" not in call_kwargs
        assert "timeInForce" not in call_kwargs

    def test_symbol_normalised_to_uppercase(self):
        mgr = _make_manager(FILLED_MARKET)
        mgr.place_order("btcusdt", "BUY", "MARKET", 0.001)
        assert mgr.client.new_order.call_args[1]["symbol"] == "BTCUSDT"


class TestPlaceLimitOrder:
    def test_returns_new_status(self):
        mgr = _make_manager(NEW_LIMIT)
        result = mgr.place_order("BTCUSDT", "SELL", "LIMIT", 0.001, price=87000)
        assert result.status == "NEW"
        assert result.order_id == 222

    def test_price_and_tif_sent(self):
        mgr = _make_manager(NEW_LIMIT)
        mgr.place_order("BTCUSDT", "SELL", "LIMIT", 0.001, price=87000)
        kw = mgr.client.new_order.call_args[1]
        assert kw["price"] == 87000.0
        assert kw["timeInForce"] == "GTC"

    def test_missing_price_raises_validation_error(self):
        mgr = _make_manager(NEW_LIMIT)
        with pytest.raises(ValidationError, match="Price is required"):
            mgr.place_order("BTCUSDT", "SELL", "LIMIT", 0.001, price=None)


class TestPlaceStopMarketOrder:
    def test_stop_price_sent(self):
        mgr = _make_manager(NEW_STOP_MARKET)
        result = mgr.place_order("ETHUSDT", "BUY", "STOP_MARKET", 0.01, stop_price=3200)
        kw = mgr.client.new_order.call_args[1]
        assert kw["stopPrice"] == 3200.0
        assert result.order_id == 333

    def test_missing_stop_price_raises(self):
        mgr = _make_manager(NEW_STOP_MARKET)
        with pytest.raises(ValidationError, match="Stop price is required"):
            mgr.place_order("ETHUSDT", "BUY", "STOP_MARKET", 0.01)


class TestPlaceStopLimitOrder:
    def test_both_price_and_stop_price_sent(self):
        mgr = _make_manager(NEW_STOP_LIMIT)
        mgr.place_order("ETHUSDT", "SELL", "STOP", 0.01, price=3100, stop_price=3150)
        kw = mgr.client.new_order.call_args[1]
        assert kw["price"] == 3100.0
        assert kw["stopPrice"] == 3150.0
        assert kw["timeInForce"] == "GTC"


# ── Validation bubbling ──────────────────────────────────────────────────────

class TestValidationBubbling:
    def test_invalid_side_raises(self):
        mgr = _make_manager({})
        with pytest.raises(ValidationError):
            mgr.place_order("BTCUSDT", "LONG", "MARKET", 0.001)

    def test_invalid_order_type_raises(self):
        mgr = _make_manager({})
        with pytest.raises(ValidationError):
            mgr.place_order("BTCUSDT", "BUY", "FOK", 0.001)

    def test_zero_quantity_raises(self):
        mgr = _make_manager({})
        with pytest.raises(ValidationError):
            mgr.place_order("BTCUSDT", "BUY", "MARKET", 0)

    def test_negative_quantity_raises(self):
        mgr = _make_manager({})
        with pytest.raises(ValidationError):
            mgr.place_order("BTCUSDT", "BUY", "MARKET", -1)

    def test_invalid_symbol_raises(self):
        mgr = _make_manager({})
        with pytest.raises(ValidationError):
            mgr.place_order("BTC/USDT", "BUY", "MARKET", 0.001)

    def test_client_not_called_on_validation_failure(self):
        mgr = _make_manager({})
        with pytest.raises(ValidationError):
            mgr.place_order("BTCUSDT", "BUY", "MARKET", -5)
        mgr.client.new_order.assert_not_called()


# ── API error propagation ────────────────────────────────────────────────────

class TestAPIErrorPropagation:
    def test_api_error_propagates(self):
        client = MagicMock()
        client.new_order.side_effect = BinanceAPIError(-1121, "Invalid symbol.")
        mgr = OrderManager(client)
        with pytest.raises(BinanceAPIError) as exc_info:
            mgr.place_order("BTCUSDT", "BUY", "MARKET", 0.001)
        assert exc_info.value.code == -1121

    def test_network_error_propagates(self):
        client = MagicMock()
        client.new_order.side_effect = ConnectionError("unreachable")
        mgr = OrderManager(client)
        with pytest.raises(ConnectionError):
            mgr.place_order("BTCUSDT", "BUY", "MARKET", 0.001)
