"""Unit tests for input validators."""
import pytest
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from bot.validators import (
    ValidationError,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
    validate_order_type,
)


class TestValidateSymbol:
    def test_valid(self):
        assert validate_symbol("btcusdt") == "BTCUSDT"

    def test_strips_whitespace(self):
        assert validate_symbol("  ETHUSDT  ") == "ETHUSDT"

    def test_empty_raises(self):
        with pytest.raises(ValidationError):
            validate_symbol("")

    def test_special_chars_raises(self):
        with pytest.raises(ValidationError):
            validate_symbol("BTC/USDT")


class TestValidateSide:
    def test_buy(self):
        assert validate_side("buy") == "BUY"

    def test_sell(self):
        assert validate_side("SELL") == "SELL"

    def test_invalid_raises(self):
        with pytest.raises(ValidationError):
            validate_side("LONG")


class TestValidateOrderType:
    def test_market(self):
        assert validate_order_type("market") == "MARKET"

    def test_limit(self):
        assert validate_order_type("LIMIT") == "LIMIT"

    def test_stop_market(self):
        assert validate_order_type("stop_market") == "STOP_MARKET"

    def test_stop(self):
        assert validate_order_type("STOP") == "STOP"

    def test_invalid_raises(self):
        with pytest.raises(ValidationError):
            validate_order_type("FOK")

    def test_empty_raises(self):
        with pytest.raises(ValidationError):
            validate_order_type("")


class TestValidateQuantity:
    def test_valid_float(self):
        assert validate_quantity("0.001") == 0.001

    def test_zero_raises(self):
        with pytest.raises(ValidationError):
            validate_quantity(0)

    def test_negative_raises(self):
        with pytest.raises(ValidationError):
            validate_quantity(-1)

    def test_non_numeric_raises(self):
        with pytest.raises(ValidationError):
            validate_quantity("abc")


class TestValidatePrice:
    def test_required_for_limit(self):
        assert validate_price("87000", "LIMIT") == 87000.0

    def test_required_for_stop(self):
        assert validate_price("3100", "STOP") == 3100.0

    def test_none_for_market(self):
        assert validate_price(None, "MARKET") is None

    def test_none_for_stop_market(self):
        assert validate_price(None, "STOP_MARKET") is None

    def test_missing_for_limit_raises(self):
        with pytest.raises(ValidationError):
            validate_price(None, "LIMIT")

    def test_missing_for_stop_raises(self):
        with pytest.raises(ValidationError):
            validate_price(None, "STOP")

    def test_negative_raises(self):
        with pytest.raises(ValidationError):
            validate_price(-100, "LIMIT")

    def test_non_numeric_raises(self):
        with pytest.raises(ValidationError):
            validate_price("abc", "LIMIT")

    def test_zero_raises(self):
        with pytest.raises(ValidationError):
            validate_price(0, "LIMIT")


class TestValidateStopPrice:
    def test_required_for_stop_market(self):
        assert validate_stop_price("3200", "STOP_MARKET") == 3200.0

    def test_required_for_stop(self):
        assert validate_stop_price("3150", "STOP") == 3150.0

    def test_none_for_market(self):
        assert validate_stop_price(None, "MARKET") is None

    def test_none_for_limit(self):
        assert validate_stop_price(None, "LIMIT") is None

    def test_missing_for_stop_market_raises(self):
        with pytest.raises(ValidationError):
            validate_stop_price(None, "STOP_MARKET")

    def test_missing_for_stop_raises(self):
        with pytest.raises(ValidationError):
            validate_stop_price(None, "STOP")

    def test_negative_raises(self):
        with pytest.raises(ValidationError):
            validate_stop_price(-50, "STOP_MARKET")

    def test_non_numeric_raises(self):
        with pytest.raises(ValidationError):
            validate_stop_price("bad", "STOP_MARKET")

    def test_zero_raises(self):
        with pytest.raises(ValidationError):
            validate_stop_price(0, "STOP")
