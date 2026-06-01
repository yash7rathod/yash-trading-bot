"""
Order placement logic for the Binance Futures Testnet Trading Bot.

Supports:
* MARKET orders  (BUY / SELL)
* LIMIT orders   (BUY / SELL)
* STOP_LIMIT orders (bonus feature — BUY / SELL)

Each public function validates its inputs via :mod:`bot.validators`,
calls the appropriate python-binance futures method, logs the full
request and response, and returns a structured result dictionary that
:mod:`main` uses for console output.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Optional

from binance.client import Client
from binance.enums import (
    FUTURE_ORDER_TYPE_LIMIT,
    FUTURE_ORDER_TYPE_MARKET,
    FUTURE_ORDER_TYPE_STOP,
    SIDE_BUY,
    SIDE_SELL,
    TIME_IN_FORCE_GTC,
)

# ORDER_TYPE_STOP_MARKET was removed in python-binance 1.0.19; define manually
ORDER_TYPE_STOP_MARKET = "STOP_MARKET"
from binance.exceptions import BinanceAPIException, BinanceOrderException

from bot.logging_config import get_logger
from bot.validators import validate_all_inputs

logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

_SIDE_MAP: dict[str, str] = {
    "BUY": SIDE_BUY,
    "SELL": SIDE_SELL,
}


def _build_result(response: dict[str, Any]) -> dict[str, Any]:
    """
    Extract and normalise the fields required by the output layer.

    Args:
        response: Raw dict returned by the Binance API.

    Returns:
        Dictionary with keys:
        ``orderId``, ``status``, ``executedQty``, ``avgPrice``,
        ``symbol``, ``side``, ``type``, ``origQty``, ``price``,
        ``raw_response``.
    """
    return {
        "orderId": response.get("orderId", "N/A"),
        "status": response.get("status", "N/A"),
        "executedQty": response.get("executedQty", "0"),
        "avgPrice": response.get("avgPrice", response.get("price", "N/A")),
        "symbol": response.get("symbol", "N/A"),
        "side": response.get("side", "N/A"),
        "type": response.get("type", "N/A"),
        "origQty": response.get("origQty", "N/A"),
        "price": response.get("price", "N/A"),
        "raw_response": response,
    }


def _log_request(order_type: str, params: dict[str, Any]) -> None:
    """Log the outgoing request parameters at INFO level."""
    logger.info(
        "Placing %s order | Params: %s",
        order_type,
        {k: str(v) for k, v in params.items()},
    )


def _log_response(response: dict[str, Any]) -> None:
    """Log the full API response at DEBUG level and a summary at INFO."""
    logger.debug("Full API response: %s", response)
    logger.info(
        "Order response | orderId=%s | status=%s | executedQty=%s | avgPrice=%s",
        response.get("orderId"),
        response.get("status"),
        response.get("executedQty"),
        response.get("avgPrice", response.get("price")),
    )


# ---------------------------------------------------------------------------
# Public order functions
# ---------------------------------------------------------------------------


def place_market_order(
    client: Client,
    symbol: str,
    side: str,
    quantity: str,
) -> dict[str, Any]:
    """
    Place a MARKET futures order on the Binance Testnet.

    Args:
        client:   Authenticated :class:`binance.client.Client`.
        symbol:   Trading pair (e.g. ``'BTCUSDT'``).
        side:     ``'BUY'`` or ``'SELL'``.
        quantity: Order quantity as a string.

    Returns:
        Normalised result dict (see :func:`_build_result`).

    Raises:
        ValueError:             On invalid input parameters.
        BinanceAPIException:    On API-level errors from Binance.
        BinanceOrderException:  On order-specific rejections.
        Exception:              On unexpected failures.
    """
    validated = validate_all_inputs(
        symbol=symbol,
        side=side,
        order_type="MARKET",
        quantity=quantity,
    )

    params: dict[str, Any] = {
        "symbol": validated["symbol"],
        "side": _SIDE_MAP[validated["side"]],
        "type": FUTURE_ORDER_TYPE_MARKET,
        "quantity": str(validated["quantity"]),
    }

    _log_request("MARKET", params)

    try:
        response: dict[str, Any] = client.futures_create_order(**params)
        _log_response(response)
        return _build_result(response)

    except BinanceAPIException as exc:
        logger.error(
            "Binance API error placing MARKET order: %s (code=%s)",
            exc.message,
            exc.code,
        )
        raise
    except BinanceOrderException as exc:
        logger.error(
            "Binance order error placing MARKET order: %s (code=%s)",
            exc.message,
            exc.code,
        )
        raise
    except Exception as exc:
        logger.error("Unexpected error placing MARKET order: %s", str(exc))
        raise


def place_limit_order(
    client: Client,
    symbol: str,
    side: str,
    quantity: str,
    price: str,
) -> dict[str, Any]:
    """
    Place a LIMIT futures order on the Binance Testnet.

    Uses ``timeInForce=GTC`` (Good-Till-Cancelled) by default.

    Args:
        client:   Authenticated :class:`binance.client.Client`.
        symbol:   Trading pair (e.g. ``'ETHUSDT'``).
        side:     ``'BUY'`` or ``'SELL'``.
        quantity: Order quantity as a string.
        price:    Limit price as a string.

    Returns:
        Normalised result dict (see :func:`_build_result`).

    Raises:
        ValueError:             On invalid input parameters.
        BinanceAPIException:    On API-level errors from Binance.
        BinanceOrderException:  On order-specific rejections.
        Exception:              On unexpected failures.
    """
    validated = validate_all_inputs(
        symbol=symbol,
        side=side,
        order_type="LIMIT",
        quantity=quantity,
        price=price,
    )

    params: dict[str, Any] = {
        "symbol": validated["symbol"],
        "side": _SIDE_MAP[validated["side"]],
        "type": FUTURE_ORDER_TYPE_LIMIT,
        "quantity": str(validated["quantity"]),
        "price": str(validated["price"]),
        "timeInForce": TIME_IN_FORCE_GTC,
    }

    _log_request("LIMIT", params)

    try:
        response: dict[str, Any] = client.futures_create_order(**params)
        _log_response(response)
        return _build_result(response)

    except BinanceAPIException as exc:
        logger.error(
            "Binance API error placing LIMIT order: %s (code=%s)",
            exc.message,
            exc.code,
        )
        raise
    except BinanceOrderException as exc:
        logger.error(
            "Binance order error placing LIMIT order: %s (code=%s)",
            exc.message,
            exc.code,
        )
        raise
    except Exception as exc:
        logger.error("Unexpected error placing LIMIT order: %s", str(exc))
        raise


def place_stop_limit_order(
    client: Client,
    symbol: str,
    side: str,
    quantity: str,
    price: str,
    stop_price: str,
) -> dict[str, Any]:
    """
    Place a STOP_LIMIT (``STOP``) futures order on the Binance Testnet.

    A STOP_LIMIT order combines a stop-trigger price (``stopPrice``)
    with a limit execution price (``price``).  When the market reaches
    ``stopPrice``, a LIMIT order at ``price`` is submitted.

    Args:
        client:      Authenticated :class:`binance.client.Client`.
        symbol:      Trading pair (e.g. ``'BTCUSDT'``).
        side:        ``'BUY'`` or ``'SELL'``.
        quantity:    Order quantity as a string.
        price:       Limit execution price as a string.
        stop_price:  Trigger price as a string.

    Returns:
        Normalised result dict (see :func:`_build_result`).

    Raises:
        ValueError:             On invalid input parameters.
        BinanceAPIException:    On API-level errors from Binance.
        BinanceOrderException:  On order-specific rejections.
        Exception:              On unexpected failures.
    """
    validated = validate_all_inputs(
        symbol=symbol,
        side=side,
        order_type="STOP_LIMIT",
        quantity=quantity,
        price=price,
        stop_price=str(stop_price),
    )

    params: dict[str, Any] = {
        "symbol": validated["symbol"],
        "side": _SIDE_MAP[validated["side"]],
        "type": FUTURE_ORDER_TYPE_STOP,   # 'STOP' in Binance Futures API
        "quantity": str(validated["quantity"]),
        "price": str(validated["price"]),
        "stopPrice": str(validated["stop_price"]),
        "timeInForce": TIME_IN_FORCE_GTC,
    }

    _log_request("STOP_LIMIT", params)

    try:
        response: dict[str, Any] = client.futures_create_order(**params)
        _log_response(response)
        return _build_result(response)

    except BinanceAPIException as exc:
        logger.error(
            "Binance API error placing STOP_LIMIT order: %s (code=%s)",
            exc.message,
            exc.code,
        )
        raise
    except BinanceOrderException as exc:
        logger.error(
            "Binance order error placing STOP_LIMIT order: %s (code=%s)",
            exc.message,
            exc.code,
        )
        raise
    except Exception as exc:
        logger.error("Unexpected error placing STOP_LIMIT order: %s", str(exc))
        raise


def place_order(
    client: Client,
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: Optional[str] = None,
    stop_price: Optional[str] = None,
) -> dict[str, Any]:
    """
    Unified dispatcher that routes to the correct order placement function.

    This is the single entry point called by :mod:`bot.cli` /
    :mod:`main`.  It delegates to :func:`place_market_order`,
    :func:`place_limit_order`, or :func:`place_stop_limit_order`
    based on ``order_type``.

    Args:
        client:      Authenticated :class:`binance.client.Client`.
        symbol:      Trading pair symbol.
        side:        ``'BUY'`` or ``'SELL'``.
        order_type:  ``'MARKET'``, ``'LIMIT'``, or ``'STOP_LIMIT'``.
        quantity:    Order quantity as a string.
        price:       Limit / stop-limit execution price (optional for MARKET).
        stop_price:  Stop-trigger price (required for STOP_LIMIT).

    Returns:
        Normalised result dict.

    Raises:
        ValueError: If ``order_type`` is not one of the supported types.
    """
    order_type_upper: str = order_type.strip().upper()

    logger.info(
        "Dispatching order | symbol=%s | side=%s | type=%s | qty=%s | price=%s | stop_price=%s",
        symbol,
        side,
        order_type_upper,
        quantity,
        price,
        stop_price,
    )

    if order_type_upper == "MARKET":
        return place_market_order(
            client=client,
            symbol=symbol,
            side=side,
            quantity=quantity,
        )

    if order_type_upper == "LIMIT":
        if price is None:
            raise ValueError("A price is required for LIMIT orders.")
        return place_limit_order(
            client=client,
            symbol=symbol,
            side=side,
            quantity=quantity,
            price=price,
        )

    if order_type_upper == "STOP_LIMIT":
        if price is None:
            raise ValueError("A limit price is required for STOP_LIMIT orders.")
        if stop_price is None:
            raise ValueError("A stop price is required for STOP_LIMIT orders.")
        return place_stop_limit_order(
            client=client,
            symbol=symbol,
            side=side,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
        )

    raise ValueError(
        f"Unsupported order type '{order_type_upper}'. "
        "Choose from: MARKET, LIMIT, STOP_LIMIT."
    )
