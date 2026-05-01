"""bot/validators.py

Pre-flight validation helpers for trading inputs.

All public functions raise :class:`ValueError` on bad input so that the CLI
and client can catch a single, predictable exception type before any network
call is made.
"""

from __future__ import annotations

import re
from typing import Optional

# ── Constants ─────────────────────────────────────────────────────────────────

# Binance USDT-M futures symbols are uppercase letters followed by "USDT"
# e.g. BTCUSDT, ETHUSDT, SOLUSDT
_SYMBOL_PATTERN = re.compile(r"^[A-Z]{2,10}USDT$")

VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET", "STOP_LIMIT"}
VALID_SIDES = {"BUY", "SELL"}


# ── Validators ────────────────────────────────────────────────────────────────


def validate_symbol(symbol: str) -> str:
    """Ensure the trading symbol is a valid USDT-M futures pair.

    Args:
        symbol: Raw symbol string provided by the user (e.g. ``"btcusdt"``).

    Returns:
        The symbol normalised to uppercase (e.g. ``"BTCUSDT"``).

    Raises:
        ValueError: If the symbol does not match the expected format.

    Example::

        sym = validate_symbol("ethusdt")  # → "ETHUSDT"
    """
    normalised = symbol.strip().upper()
    if not _SYMBOL_PATTERN.match(normalised):
        raise ValueError(
            f"Invalid symbol '{symbol}'. Expected format: <BASE>USDT (e.g. BTCUSDT)."
        )
    return normalised


def validate_positive_float(value: float, field_name: str = "value") -> float:
    """Ensure a numeric field is strictly greater than zero.

    Args:
        value: The numeric value to validate.
        field_name: Human-readable label used in the error message.

    Returns:
        The original ``value`` if valid.

    Raises:
        ValueError: If ``value`` is not a positive finite number.

    Example::

        qty = validate_positive_float(0.5, "quantity")
    """
    if not isinstance(value, (int, float)):
        raise ValueError(f"'{field_name}' must be numeric, got {type(value).__name__}.")
    if value <= 0:
        raise ValueError(f"'{field_name}' must be greater than 0, got {value}.")
    return float(value)


def validate_side(side: str) -> str:
    """Ensure the order side is either BUY or SELL.

    Args:
        side: Raw side string (case-insensitive).

    Returns:
        Normalised uppercase side string.

    Raises:
        ValueError: If the side is not ``"BUY"`` or ``"SELL"``.
    """
    normalised = side.strip().upper()
    if normalised not in VALID_SIDES:
        raise ValueError(
            f"Invalid side '{side}'. Must be one of: {sorted(VALID_SIDES)}."
        )
    return normalised


def validate_order_type(order_type: str) -> str:
    """Ensure the order type is one supported by this bot.

    Args:
        order_type: Raw order type string (case-insensitive).

    Returns:
        Normalised uppercase order type string.

    Raises:
        ValueError: If the order type is not in :data:`VALID_ORDER_TYPES`.
    """
    normalised = order_type.strip().upper()
    if normalised not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Invalid order type '{order_type}'. Must be one of: {sorted(VALID_ORDER_TYPES)}."
        )
    return normalised


def validate_limit_price_present(
    order_type: str, price: Optional[float]
) -> None:
    """Pre-flight check: LIMIT and STOP_LIMIT orders must include a price.

    Args:
        order_type: Normalised order type (e.g. ``"LIMIT"``).
        price: The price value supplied by the user, or ``None`` if omitted.

    Raises:
        ValueError: If a price-dependent order type is submitted without a price.
    """
    price_required_types = {"LIMIT", "STOP_LIMIT"}
    if order_type in price_required_types and (price is None or price <= 0):
        raise ValueError(
            f"Order type '{order_type}' requires a valid --price argument."
        )


def validate_stop_price_present(
    order_type: str, stop_price: Optional[float]
) -> None:
    """Pre-flight check: STOP_LIMIT orders must include a stop price.

    Args:
        order_type: Normalised order type.
        stop_price: The stop-trigger price, or ``None`` if omitted.

    Raises:
        ValueError: If a STOP_LIMIT order is submitted without a stop price.
    """
    if order_type == "STOP_LIMIT" and (stop_price is None or stop_price <= 0):
        raise ValueError(
            "Order type 'STOP_LIMIT' requires a valid --stop-price argument."
        )
