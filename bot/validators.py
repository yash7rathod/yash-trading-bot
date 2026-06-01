"""
Input validation for CLI arguments passed to the Trading Bot.

All public functions raise :class:`ValueError` with a human-readable
message when validation fails.  They return the (possibly normalised)
value on success so callers can use them inline.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Optional

from bot.logging_config import get_logger

logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# Allowed enumerations
# ---------------------------------------------------------------------------
VALID_ORDER_TYPES: frozenset[str] = frozenset({"MARKET", "LIMIT", "STOP_LIMIT"})
VALID_SIDES: frozenset[str] = frozenset({"BUY", "SELL"})

# Minimum / maximum safeguards (generic; symbol-specific limits are enforced
# server-side by Binance).
MIN_QUANTITY: Decimal = Decimal("0.000001")
MAX_QUANTITY: Decimal = Decimal("9999999")
MIN_PRICE: Decimal = Decimal("0.000001")
MAX_PRICE: Decimal = Decimal("99999999")


# ---------------------------------------------------------------------------
# Individual validators
# ---------------------------------------------------------------------------


def validate_symbol(symbol: str) -> str:
    """
    Validate and normalise a Binance futures trading symbol.

    Rules:
    * Must be a non-empty string.
    * Converted to uppercase.
    * Must contain only alphanumeric characters.

    Args:
        symbol: Raw symbol string from the CLI (e.g. ``'btcusdt'``).

    Returns:
        Upper-cased symbol string (e.g. ``'BTCUSDT'``).

    Raises:
        ValueError: If the symbol is empty or contains invalid characters.
    """
    if not symbol or not symbol.strip():
        raise ValueError("Symbol must be a non-empty string.")

    normalised: str = symbol.strip().upper()

    if not normalised.isalnum():
        raise ValueError(
            f"Symbol '{normalised}' contains invalid characters. "
            "Only alphanumeric characters are allowed (e.g. BTCUSDT)."
        )

    logger.debug("Symbol validated: %s", normalised)
    return normalised


def validate_side(side: str) -> str:
    """
    Validate the order side.

    Args:
        side: One of ``'BUY'`` or ``'SELL'`` (case-insensitive).

    Returns:
        Upper-cased side string.

    Raises:
        ValueError: If the side is not ``BUY`` or ``SELL``.
    """
    normalised: str = side.strip().upper()

    if normalised not in VALID_SIDES:
        raise ValueError(
            f"Invalid side '{normalised}'. Must be one of: "
            + ", ".join(sorted(VALID_SIDES))
            + "."
        )

    logger.debug("Side validated: %s", normalised)
    return normalised


def validate_order_type(order_type: str) -> str:
    """
    Validate the order type.

    Supported types: ``MARKET``, ``LIMIT``, ``STOP_LIMIT``.

    Args:
        order_type: Raw order type string from the CLI.

    Returns:
        Upper-cased order type string.

    Raises:
        ValueError: If the order type is not recognised.
    """
    normalised: str = order_type.strip().upper()

    if normalised not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Invalid order type '{normalised}'. Must be one of: "
            + ", ".join(sorted(VALID_ORDER_TYPES))
            + "."
        )

    logger.debug("Order type validated: %s", normalised)
    return normalised


def validate_quantity(quantity: str) -> Decimal:
    """
    Validate the order quantity.

    Args:
        quantity: String representation of a positive decimal number.

    Returns:
        A :class:`~decimal.Decimal` representing the quantity.

    Raises:
        ValueError: If the quantity is not a positive number within
                    the accepted range.
    """
    try:
        qty: Decimal = Decimal(str(quantity).strip())
    except InvalidOperation:
        raise ValueError(
            f"Quantity '{quantity}' is not a valid number."
        )

    if qty <= 0:
        raise ValueError(
            f"Quantity must be greater than zero. Got: {qty}."
        )

    if qty < MIN_QUANTITY:
        raise ValueError(
            f"Quantity {qty} is below the minimum allowed value of {MIN_QUANTITY}."
        )

    if qty > MAX_QUANTITY:
        raise ValueError(
            f"Quantity {qty} exceeds the maximum allowed value of {MAX_QUANTITY}."
        )

    logger.debug("Quantity validated: %s", qty)
    return qty


def validate_price(price: Optional[str], order_type: str) -> Optional[Decimal]:
    """
    Validate the limit / stop price depending on the order type.

    * ``MARKET`` orders do **not** require a price; if one is provided
      it is ignored and ``None`` is returned.
    * ``LIMIT`` and ``STOP_LIMIT`` orders **require** a positive price.

    Args:
        price:      String representation of the price, or ``None``.
        order_type: Normalised order type (``'MARKET'``, ``'LIMIT'``,
                    or ``'STOP_LIMIT'``).

    Returns:
        A :class:`~decimal.Decimal` for LIMIT / STOP_LIMIT orders, or
        ``None`` for MARKET orders.

    Raises:
        ValueError: If the price is missing for a LIMIT / STOP_LIMIT
                    order, or if the supplied value is not a positive
                    decimal number.
    """
    if order_type == "MARKET":
        if price is not None:
            logger.warning(
                "Price '%s' provided for MARKET order — it will be ignored.", price
            )
        return None

    # LIMIT or STOP_LIMIT — price is mandatory
    if price is None:
        raise ValueError(
            f"A price must be provided for {order_type} orders "
            "(use --price <value>)."
        )

    try:
        p: Decimal = Decimal(str(price).strip())
    except InvalidOperation:
        raise ValueError(f"Price '{price}' is not a valid number.")

    if p <= 0:
        raise ValueError(f"Price must be greater than zero. Got: {p}.")

    if p < MIN_PRICE:
        raise ValueError(
            f"Price {p} is below the minimum allowed value of {MIN_PRICE}."
        )

    if p > MAX_PRICE:
        raise ValueError(
            f"Price {p} exceeds the maximum allowed value of {MAX_PRICE}."
        )

    logger.debug("Price validated: %s", p)
    return p


def validate_stop_price(
    stop_price: Optional[str], order_type: str
) -> Optional[Decimal]:
    """
    Validate the stop-trigger price for STOP_LIMIT orders.

    Required **only** when ``order_type == 'STOP_LIMIT'``.

    Args:
        stop_price: String representation of the stop price, or ``None``.
        order_type: Normalised order type string.

    Returns:
        A :class:`~decimal.Decimal` for STOP_LIMIT orders, or ``None``
        for other order types.

    Raises:
        ValueError: If the stop price is missing for a STOP_LIMIT order
                    or if the value is not a positive decimal number.
    """
    if order_type != "STOP_LIMIT":
        return None

    if stop_price is None:
        raise ValueError(
            "A stop price must be provided for STOP_LIMIT orders "
            "(use --stop_price <value>)."
        )

    try:
        sp: Decimal = Decimal(str(stop_price).strip())
    except InvalidOperation:
        raise ValueError(f"Stop price '{stop_price}' is not a valid number.")

    if sp <= 0:
        raise ValueError(f"Stop price must be greater than zero. Got: {sp}.")

    logger.debug("Stop price validated: %s", sp)
    return sp


def validate_all_inputs(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: Optional[str] = None,
    stop_price: Optional[str] = None,
) -> dict:
    """
    Run all validators in sequence and return a clean parameter dict.

    This is the single entry point called by :mod:`bot.orders` before
    placing any order.

    Args:
        symbol:     Trading pair symbol (e.g. ``'BTCUSDT'``).
        side:       ``'BUY'`` or ``'SELL'``.
        order_type: ``'MARKET'``, ``'LIMIT'``, or ``'STOP_LIMIT'``.
        quantity:   Positive decimal quantity as a string.
        price:      Limit price as a string (required for LIMIT /
                    STOP_LIMIT orders).
        stop_price: Stop-trigger price as a string (required for
                    STOP_LIMIT orders).

    Returns:
        Dictionary with normalised and typed fields::

            {
                "symbol":     str,
                "side":       str,
                "order_type": str,
                "quantity":   Decimal,
                "price":      Optional[Decimal],
                "stop_price": Optional[Decimal],
            }

    Raises:
        ValueError: On the first validation failure encountered.
    """
    logger.info("Validating order inputs...")

    validated_symbol: str = validate_symbol(symbol)
    validated_side: str = validate_side(side)
    validated_order_type: str = validate_order_type(order_type)
    validated_quantity: Decimal = validate_quantity(quantity)
    validated_price: Optional[Decimal] = validate_price(price, validated_order_type)
    validated_stop_price: Optional[Decimal] = validate_stop_price(
        stop_price, validated_order_type
    )

    result: dict = {
        "symbol": validated_symbol,
        "side": validated_side,
        "order_type": validated_order_type,
        "quantity": validated_quantity,
        "price": validated_price,
        "stop_price": validated_stop_price,
    }

    logger.info("All inputs validated successfully: %s", result)
    return result
