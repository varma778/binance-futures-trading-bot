#!/usr/bin/env python3
"""CLI entry point for the Binance Futures Testnet trading bot."""
from __future__ import annotations

import argparse
import os
import sys

from bot.client import BinanceAPIError, BinanceClient
from bot.logging_config import setup_logging
from bot.orders import OrderManager
from bot.validators import ValidationError

logger = setup_logging()


# ──────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────

def _get_credentials() -> tuple[str, str]:
    """Read API credentials from env vars or prompt the user."""
    api_key = os.environ.get("BINANCE_API_KEY", "").strip()
    api_secret = os.environ.get("BINANCE_API_SECRET", "").strip()

    if not api_key:
        api_key = input("Enter your Binance Testnet API Key: ").strip()
    if not api_secret:
        api_secret = input("Enter your Binance Testnet API Secret: ").strip()

    if not api_key or not api_secret:
        print("ERROR: API key and secret are required.")
        sys.exit(1)

    return api_key, api_secret


def _print_request_summary(args: argparse.Namespace) -> None:
    print("\n" + "=" * 50)
    print("  ORDER REQUEST SUMMARY")
    print("=" * 50)
    print(f"  Symbol     : {args.symbol.upper()}")
    print(f"  Side       : {args.side.upper()}")
    print(f"  Order Type : {args.order_type.upper()}")
    print(f"  Quantity   : {args.quantity}")
    if args.price:
        print(f"  Price      : {args.price}")
    if hasattr(args, "stop_price") and args.stop_price:
        print(f"  Stop Price : {args.stop_price}")
    print("=" * 50 + "\n")


# ──────────────────────────────────────────────
# Argument parser
# ──────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Place orders on Binance Futures Testnet (USDT-M)",
        formatter_class=argparse.RawTextHelpFormatter,
    )

    parser.add_argument(
        "--symbol", "-s",
        required=True,
        help="Trading pair symbol, e.g. BTCUSDT",
    )
    parser.add_argument(
        "--side",
        required=True,
        choices=["BUY", "SELL", "buy", "sell"],
        help="Order side: BUY or SELL",
    )
    parser.add_argument(
        "--type", "-t",
        dest="order_type",
        required=True,
        choices=["MARKET", "LIMIT", "STOP_MARKET", "STOP", "market", "limit", "stop_market", "stop"],
        help="Order type: MARKET | LIMIT | STOP_MARKET | STOP",
    )
    parser.add_argument(
        "--quantity", "-q",
        required=True,
        type=float,
        help="Order quantity (e.g. 0.001)",
    )
    parser.add_argument(
        "--price", "-p",
        type=float,
        default=None,
        help="Limit price (required for LIMIT / STOP orders)",
    )
    parser.add_argument(
        "--stop-price",
        type=float,
        default=None,
        dest="stop_price",
        help="Stop trigger price (required for STOP_MARKET / STOP orders)",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging verbosity (default: INFO)",
    )

    return parser


# ──────────────────────────────────────────────
# Main
# ──────────────────────────────────────────────

def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    # Re-initialise logger with chosen level
    setup_logging(args.log_level)

    _print_request_summary(args)

    api_key, api_secret = _get_credentials()

    client = BinanceClient(api_key=api_key, api_secret=api_secret)
    manager = OrderManager(client)

    try:
        result = manager.place_order(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )

        print("\n[SUCCESS] Order placed successfully!\n")
        print(result.summary())

    except ValidationError as exc:
        logger.error("Validation error: %s", exc)
        print(f"\n[ERROR] Validation error: {exc}\n")
        sys.exit(2)

    except BinanceAPIError as exc:
        logger.error("Binance API error: code=%s msg=%s", exc.code, exc.message)
        print(f"\n[ERROR] Binance API error [{exc.code}]: {exc.message}\n")
        sys.exit(3)

    except (ConnectionError, TimeoutError) as exc:
        logger.error("Network error: %s", exc)
        print(f"\n[ERROR] Network error: {exc}\n")
        sys.exit(4)

    except Exception as exc:
        logger.exception("Unexpected error: %s", exc)
        print(f"\n[ERROR] Unexpected error: {exc}\n")
        sys.exit(5)


if __name__ == "__main__":
    main()
