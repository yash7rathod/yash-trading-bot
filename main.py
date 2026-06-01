"""
Entry point for the Binance Futures Testnet Trading Bot.

Usage
-----
Place a MARKET order::

    python main.py --symbol BTCUSDT --side BUY --order_type MARKET --quantity 0.01

Place a LIMIT order::

    python main.py --symbol ETHUSDT --side SELL --order_type LIMIT \\
                   --quantity 0.5 --price 3500

Place a STOP_LIMIT order::

    python main.py --symbol BTCUSDT --side BUY --order_type STOP_LIMIT \\
                   --quantity 0.01 --price 68500 --stop_price 68000

Run ``python main.py --help`` for full usage information.
"""

from __future__ import annotations

import sys

from binance.exceptions import BinanceAPIException, BinanceOrderException

from bot.cli import (
    parse_args,
    print_error,
    print_order_result,
    print_request_summary,
)
from bot.client import create_client
from bot.logging_config import get_logger, setup_logging
from bot.orders import place_order

# Initialise the root logger before doing anything else
setup_logging()
logger = get_logger(__name__)


def main() -> int:
    """
    Main application entry point.

    Orchestrates the full order placement workflow:

    1. Parse CLI arguments.
    2. Print a human-readable request summary.
    3. Create an authenticated Binance Futures Testnet client.
    4. Dispatch the order via :func:`bot.orders.place_order`.
    5. Print the order result.
    6. Return an exit code (0 = success, 1 = failure).

    Returns:
        ``0`` on success, ``1`` on any error.
    """
    # ------------------------------------------------------------------
    # Step 1 – Parse CLI arguments
    # ------------------------------------------------------------------
    args = parse_args()

    logger.info(
        "Trading Bot started | symbol=%s | side=%s | type=%s | qty=%s | price=%s | stop_price=%s",
        args.symbol,
        args.side,
        args.order_type,
        args.quantity,
        args.price,
        args.stop_price,
    )

    # ------------------------------------------------------------------
    # Step 2 – Print request summary
    # ------------------------------------------------------------------
    print_request_summary(
        symbol=args.symbol,
        side=args.side,
        order_type=args.order_type,
        quantity=args.quantity,
        price=args.price,
        stop_price=args.stop_price,
    )

    try:
        # --------------------------------------------------------------
        # Step 3 – Create authenticated Binance client
        # --------------------------------------------------------------
        client = create_client()

        # --------------------------------------------------------------
        # Step 4 – Place the order
        # --------------------------------------------------------------
        result = place_order(
            client=client,
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )

        # --------------------------------------------------------------
        # Step 5 – Print the result
        # --------------------------------------------------------------
        print_order_result(result)
        logger.info("Trading Bot finished successfully.")
        return 0

    except EnvironmentError as exc:
        # Missing API credentials
        logger.error("Environment error: %s", str(exc))
        print_error(str(exc))
        return 1

    except ValueError as exc:
        # Input validation failure
        logger.error("Validation error: %s", str(exc))
        print_error(f"Invalid input — {exc}")
        return 1

    except BinanceAPIException as exc:
        # Binance API rejected the request
        logger.error(
            "Binance API error: %s (HTTP %s, code=%s)",
            exc.message,
            exc.status_code,
            exc.code,
        )
        print_error(
            f"Binance API error (code {exc.code}): {exc.message}"
        )
        return 1

    except BinanceOrderException as exc:
        # Order-specific rejection
        logger.error(
            "Binance order error: %s (code=%s)", exc.message, exc.code
        )
        print_error(f"Order rejected (code {exc.code}): {exc.message}")
        return 1

    except ConnectionError as exc:
        # Network failure
        logger.error("Network error: %s", str(exc))
        print_error(
            f"Network failure — could not reach Binance Testnet: {exc}"
        )
        return 1

    except Exception as exc:  # noqa: BLE001
        # Catch-all for truly unexpected errors
        logger.exception("Unexpected error: %s", str(exc))
        print_error(f"Unexpected error: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
