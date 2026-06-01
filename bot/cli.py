"""
Command-line interface for the Binance Futures Trading Bot.

Defines all CLI arguments, parses them from ``sys.argv``, and provides
a helper to pretty-print order results to stdout.
"""

from __future__ import annotations

import argparse
import json
from typing import Any, Optional

from .logging_config import get_logger

logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    """
    Build and return the :class:`argparse.ArgumentParser` for the bot.

    All arguments are mapped to their corresponding order parameters.
    ``--price`` and ``--stop_price`` are optional at the parser level;
    :mod:`bot.validators` enforces the requirement based on order type.

    Returns:
        A configured :class:`argparse.ArgumentParser` instance.
    """
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description=(
            "Binance Futures Testnet Trading Bot  |  "
            "Supports MARKET, LIMIT, and STOP_LIMIT orders."
        ),
        formatter_class=argparse.RawTextHelpFormatter,
        epilog=(
            "Examples:\n"
            "  # Market buy 0.01 BTC\n"
            "  python main.py --symbol BTCUSDT --side BUY "
            "--order_type MARKET --quantity 0.01\n\n"
            "  # Limit sell 0.5 ETH at 3500 USDT\n"
            "  python main.py --symbol ETHUSDT --side SELL "
            "--order_type LIMIT --quantity 0.5 --price 3500\n\n"
            "  # Stop-limit buy 0.01 BTC (stop=68000, limit=68500)\n"
            "  python main.py --symbol BTCUSDT --side BUY "
            "--order_type STOP_LIMIT --quantity 0.01 "
            "--price 68500 --stop_price 68000\n"
        ),
    )

    parser.add_argument(
        "--symbol",
        type=str,
        required=True,
        metavar="SYMBOL",
        help=(
            "Trading pair symbol on Binance Futures Testnet.\n"
            "Examples: BTCUSDT, ETHUSDT, BNBUSDT"
        ),
    )

    parser.add_argument(
        "--side",
        type=str,
        required=True,
        metavar="SIDE",
        choices=["BUY", "SELL", "buy", "sell"],
        help="Order side: BUY or SELL (case-insensitive).",
    )

    parser.add_argument(
        "--order_type",
        type=str,
        required=True,
        metavar="ORDER_TYPE",
        choices=[
            "MARKET", "LIMIT", "STOP_LIMIT",
            "market", "limit", "stop_limit",
        ],
        help="Order type: MARKET, LIMIT, or STOP_LIMIT (case-insensitive).",
    )

    parser.add_argument(
        "--quantity",
        type=str,
        required=True,
        metavar="QUANTITY",
        help="Order quantity (positive decimal number).\nExample: 0.01",
    )

    parser.add_argument(
        "--price",
        type=str,
        required=False,
        default=None,
        metavar="PRICE",
        help=(
            "Limit / stop-limit execution price.\n"
            "Required for LIMIT and STOP_LIMIT orders.\n"
            "Ignored for MARKET orders.\n"
            "Example: 68000"
        ),
    )

    parser.add_argument(
        "--stop_price",
        type=str,
        required=False,
        default=None,
        metavar="STOP_PRICE",
        help=(
            "Stop-trigger price (STOP_LIMIT orders only).\n"
            "Required for STOP_LIMIT orders.\n"
            "Example: 67500"
        ),
    )

    return parser


def parse_args(args: Optional[list[str]] = None) -> argparse.Namespace:
    """
    Parse and return CLI arguments.

    Args:
        args: Explicit argument list (used in tests).  When ``None``
              :mod:`argparse` reads from ``sys.argv``.

    Returns:
        An :class:`argparse.Namespace` with attributes:
        ``symbol``, ``side``, ``order_type``, ``quantity``,
        ``price``, ``stop_price``.
    """
    parser = build_parser()
    namespace = parser.parse_args(args)
    logger.debug("Parsed CLI arguments: %s", vars(namespace))
    return namespace


# ---------------------------------------------------------------------------
# Output helpers
# ---------------------------------------------------------------------------


def print_request_summary(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: Optional[str],
    stop_price: Optional[str],
) -> None:
    """
    Print a formatted order request summary to stdout.

    Args:
        symbol:     Trading pair symbol.
        side:       ``'BUY'`` or ``'SELL'``.
        order_type: ``'MARKET'``, ``'LIMIT'``, or ``'STOP_LIMIT'``.
        quantity:   Order quantity string.
        price:      Limit price string or ``None``.
        stop_price: Stop price string or ``None``.
    """
    separator = "=" * 60
    print(separator)
    print("         ORDER REQUEST SUMMARY")
    print(separator)
    print(f"  Symbol     : {symbol.upper()}")
    print(f"  Side       : {side.upper()}")
    print(f"  Order Type : {order_type.upper()}")
    print(f"  Quantity   : {quantity}")
    if price:
        print(f"  Price      : {price}")
    if stop_price:
        print(f"  Stop Price : {stop_price}")
    print(separator)
    print()


def print_order_result(result: dict[str, Any]) -> None:
    """
    Print a formatted order result to stdout.

    Displays ``orderId``, ``status``, ``executedQty``, and
    ``avgPrice``, followed by a success banner.

    Args:
        result: Normalised result dict returned by :mod:`bot.orders`.
    """
    separator = "=" * 60
    avg_price: str = result.get("avgPrice", "N/A") or "N/A"
    # Binance returns "0" for avgPrice on newly placed (not yet filled) orders
    if avg_price == "0" or avg_price == "0.00000":
        avg_price = "N/A (order not yet filled)"

    print(separator)
    print("         ORDER RESPONSE")
    print(separator)
    print(f"  Order ID     : {result.get('orderId', 'N/A')}")
    print(f"  Status       : {result.get('status', 'N/A')}")
    print(f"  Symbol       : {result.get('symbol', 'N/A')}")
    print(f"  Side         : {result.get('side', 'N/A')}")
    print(f"  Order Type   : {result.get('type', 'N/A')}")
    print(f"  Orig Qty     : {result.get('origQty', 'N/A')}")
    print(f"  Executed Qty : {result.get('executedQty', '0')}")
    print(f"  Avg Price    : {avg_price}")
    print(separator)
    print()
    print("  [OK]  Order placed successfully!")
    print()


def print_error(message: str) -> None:
    """
    Print a formatted error message to stdout.

    Args:
        message: Human-readable error description.
    """
    separator = "=" * 60
    print(separator)
    print("         [FAILED]  ORDER FAILED")
    print(separator)
    print(f"  Error: {message}")
    print(separator)
    print()
