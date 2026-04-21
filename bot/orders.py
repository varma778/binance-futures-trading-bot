"""Order placement logic – sits between the client and the CLI."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .client import BinanceClient
from .logging_config import setup_logging
from .validators import (
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)

logger = setup_logging()


@dataclass
class OrderResult:
    order_id: int
    symbol: str
    side: str
    order_type: str
    status: str
    orig_qty: str
    executed_qty: str
    avg_price: str
    raw: dict

    def summary(self) -> str:
        lines = [
            "─" * 50,
            f"  Order ID    : {self.order_id}",
            f"  Symbol      : {self.symbol}",
            f"  Side        : {self.side}",
            f"  Type        : {self.order_type}",
            f"  Status      : {self.status}",
            f"  Orig Qty    : {self.orig_qty}",
            f"  Executed Qty: {self.executed_qty}",
            f"  Avg Price   : {self.avg_price}",
            "─" * 50,
        ]
        return "\n".join(lines)


def _parse_result(raw: dict) -> OrderResult:
    return OrderResult(
        order_id=raw.get("orderId", 0),
        symbol=raw.get("symbol", ""),
        side=raw.get("side", ""),
        order_type=raw.get("type", ""),
        status=raw.get("status", ""),
        orig_qty=raw.get("origQty", "0"),
        executed_qty=raw.get("executedQty", "0"),
        avg_price=raw.get("avgPrice", raw.get("price", "0")),
        raw=raw,
    )


class OrderManager:
    def __init__(self, client: BinanceClient):
        self.client = client

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float | str,
        price: float | str | None = None,
        stop_price: float | str | None = None,
    ) -> OrderResult:
        # Validate
        symbol = validate_symbol(symbol)
        side = validate_side(side)
        order_type = validate_order_type(order_type)
        quantity = validate_quantity(quantity)
        price = validate_price(price, order_type)
        stop_price = validate_stop_price(stop_price, order_type)

        params: dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
        }

        if price is not None:
            params["price"] = price
            params["timeInForce"] = "GTC"

        if stop_price is not None:
            params["stopPrice"] = stop_price

        logger.info(
            "Placing %s %s order | symbol=%s qty=%s price=%s stopPrice=%s",
            side,
            order_type,
            symbol,
            quantity,
            price,
            stop_price,
        )

        raw = self.client.new_order(**params)
        result = _parse_result(raw)

        logger.info(
            "Order placed successfully | orderId=%s status=%s executedQty=%s avgPrice=%s",
            result.order_id,
            result.status,
            result.executed_qty,
            result.avg_price,
        )

        return result
