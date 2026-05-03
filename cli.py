#!/usr/bin/env python3
"""
cli.py — Binance USDT-M Futures Testnet Order CLI

Usage examples:
    # Market BUY
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

    # Limit SELL
    python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.1 --price 3200

    # Enable verbose / debug logging
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 --log-level DEBUG
"""

from __future__ import annotations

import argparse
import os
import sys
from textwrap import dedent

from dotenv import load_dotenv

from bot.client import BinanceFuturesClient, BinanceAPIError, BinanceNetworkError
from bot.logging_config import setup_logging, get_logger
from bot.orders import place_order, OrderResult
from bot.validators import validate_all


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _print_separator(char: str = "─", width: int = 60) -> None:
    print(char * width)


def _print_order_summary(params: dict, result: OrderResult) -> None:
    """Pretty-print the order request and response."""
    _print_separator()
    print("  BINANCE FUTURES TESTNET — ORDER SUMMARY")
    _print_separator()

    print("\n  📋  Request")
    print(f"      Symbol   : {params['symbol']}")
    print(f"      Side     : {params['side']}")
    print(f"      Type     : {params['order_type']}")
    print(f"      Quantity : {params['quantity']}")
    if params.get("price"):
        print(f"      Price    : {params['price']}")

    print()
    if result.success:
        print("  ✅  Order Placed Successfully\n")
        print("  📄  Response")
        print(f"      Order ID       : {result.order_id}")
        print(f"      Client OID     : {result.client_order_id}")
        print(f"      Symbol         : {result.symbol}")
        print(f"      Side           : {result.side}")
        print(f"      Type           : {result.order_type}")
        print(f"      Status         : {result.status}")
        print(f"      Orig Qty       : {result.orig_qty}")
        print(f"      Executed Qty   : {result.executed_qty}")
        print(f"      Avg Price      : {result.avg_price}")
        print(f"      Price (set)    : {result.price}")
        print(f"      Time-in-Force  : {result.time_in_force}")
    else:
        print("  ❌  Order Failed\n")
        print(f"  Error: {result.error_message}")

    print()
    _print_separator()


# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------

def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cli.py",
        description=dedent("""\
            Place MARKET or LIMIT orders on Binance USDT-M Futures Testnet.
            API credentials are read from the .env file (BINANCE_API_KEY,
            BINANCE_API_SECRET) or from environment variables.
        """),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=dedent("""\
            Examples:
              python cli.py --symbol BTCUSDT --side BUY  --type MARKET --quantity 0.001
              python cli.py --symbol ETHUSDT --side SELL --type LIMIT  --quantity 0.1 --price 3200
        """),
    )
    parser.add_argument(
        "--symbol", required=True,
        help="Trading pair symbol, e.g. BTCUSDT",
    )
    parser.add_argument(
        "--side", required=True,
        choices=["BUY", "SELL", "buy", "sell"],
        help="Order side: BUY or SELL",
    )
    parser.add_argument(
        "--type", dest="order_type", required=True,
        choices=["MARKET", "LIMIT", "market", "limit"],
        help="Order type: MARKET or LIMIT",
    )
    parser.add_argument(
        "--quantity", required=True, type=float,
        help="Order quantity (base asset)",
    )
    parser.add_argument(
        "--price", required=False, type=float, default=None,
        help="Limit price (required for LIMIT orders)",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        help="Logging verbosity (default: INFO)",
    )
    return parser


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> int:
    """Entry point. Returns exit code (0 = success, 1 = failure)."""
    parser = _build_parser()
    args = parser.parse_args()

    # --- Logging ---
    setup_logging(level=args.log_level)
    logger = get_logger(__name__)
    logger.debug("CLI args: %s", vars(args))

    # --- Load credentials ---
    load_dotenv()
    api_key = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()

    if not api_key or not api_secret:
        print(
            "\n[ERROR] BINANCE_API_KEY and BINANCE_API_SECRET must be set "
            "in .env or as environment variables.\n"
        )
        logger.error("Missing API credentials.")
        return 1

    # --- Validate inputs ---
    try:
        params = validate_all(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
        )
    except ValueError as exc:
        print(f"\n[VALIDATION ERROR] {exc}\n")
        logger.error("Validation failed: %s", exc)
        return 1

    logger.debug("Validated params: %s", params)

    # --- Execute order ---
    try:
        with BinanceFuturesClient(api_key, api_secret) as client:
            # Optional connectivity check
            if not client.ping():
                print("\n[WARNING] Binance Testnet ping failed — proceeding anyway.\n")
                logger.warning("Ping to Binance Testnet failed.")

            result = place_order(
                client=client,
                symbol=params["symbol"],
                side=params["side"],
                order_type=params["order_type"],
                quantity=params["quantity"],
                price=params["price"],
            )
    except BinanceNetworkError as exc:
        print(f"\n[NETWORK ERROR] {exc}\n")
        logger.error("Network error: %s", exc)
        return 1
    except BinanceAPIError as exc:
        print(f"\n[API ERROR] {exc}\n")
        logger.error("API error: %s", exc)
        return 1
    except Exception as exc:  # noqa: BLE001
        print(f"\n[UNEXPECTED ERROR] {exc}\n")
        logger.exception("Unexpected error: %s", exc)
        return 1

    # --- Print summary ---
    _print_order_summary(params, result)

    return 0 if result.success else 1


if __name__ == "__main__":
    sys.exit(main())
