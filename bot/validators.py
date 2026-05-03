"""
Input validation for CLI arguments before hitting the Binance API.
All validators raise ValueError with a human-readable message on failure.
"""

from __future__ import annotations

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT"}

# Rough sanity bounds — not exchange-specific minimums
MIN_QUANTITY = 1e-8
MAX_QUANTITY = 1_000_000.0
MIN_PRICE = 1e-8
MAX_PRICE = 10_000_000.0


def validate_symbol(symbol: str) -> str:
    """
    Return the symbol in upper-case after basic sanity checks.

    Raises:
        ValueError: If symbol is empty or contains non-alphanumeric characters.
    """
    symbol = symbol.strip().upper()
    if not symbol:
        raise ValueError("Symbol must not be empty.")
    if not symbol.isalnum():
        raise ValueError(
            f"Symbol '{symbol}' contains invalid characters. "
            "Use alphanumeric characters only (e.g. BTCUSDT)."
        )
    return symbol


def validate_side(side: str) -> str:
    """
    Return normalised side string (BUY | SELL).

    Raises:
        ValueError: If side is not BUY or SELL.
    """
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValueError(
            f"Invalid side '{side}'. Must be one of: {', '.join(sorted(VALID_SIDES))}."
        )
    return side


def validate_order_type(order_type: str) -> str:
    """
    Return normalised order type string (MARKET | LIMIT).

    Raises:
        ValueError: If order_type is not MARKET or LIMIT.
    """
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Invalid order type '{order_type}'. "
            f"Must be one of: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    return order_type


def validate_quantity(quantity: float) -> float:
    """
    Validate the order quantity is a positive finite number.

    Raises:
        ValueError: If quantity is non-positive, non-finite, or out of range.
    """
    if not isinstance(quantity, (int, float)):
        raise ValueError("Quantity must be a number.")
    if quantity != quantity:  # NaN check
        raise ValueError("Quantity must not be NaN.")
    if quantity <= 0:
        raise ValueError(f"Quantity must be positive; got {quantity}.")
    if quantity < MIN_QUANTITY:
        raise ValueError(f"Quantity {quantity} is below the minimum ({MIN_QUANTITY}).")
    if quantity > MAX_QUANTITY:
        raise ValueError(f"Quantity {quantity} exceeds the maximum ({MAX_QUANTITY}).")
    return float(quantity)


def validate_price(price: float | None, order_type: str) -> float | None:
    """
    Validate the order price.

    Rules:
    - LIMIT orders  → price is required and must be positive.
    - MARKET orders → price must be None (ignored if provided with a warning).

    Raises:
        ValueError: If price is missing for LIMIT orders or invalid.
    """
    order_type = order_type.strip().upper()

    if order_type == "LIMIT":
        if price is None:
            raise ValueError("--price is required for LIMIT orders.")
        if not isinstance(price, (int, float)):
            raise ValueError("Price must be a number.")
        if price != price:
            raise ValueError("Price must not be NaN.")
        if price <= 0:
            raise ValueError(f"Price must be positive; got {price}.")
        if price < MIN_PRICE:
            raise ValueError(f"Price {price} is below the minimum ({MIN_PRICE}).")
        if price > MAX_PRICE:
            raise ValueError(f"Price {price} exceeds the maximum ({MAX_PRICE}).")
        return float(price)

    # MARKET order — price not used
    return None


def validate_all(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: float | None,
) -> dict:
    """
    Run all validators and return a dict of cleaned, normalised values.

    Raises:
        ValueError: On the first validation failure encountered.
    """
    cleaned_symbol = validate_symbol(symbol)
    cleaned_side = validate_side(side)
    cleaned_type = validate_order_type(order_type)
    cleaned_quantity = validate_quantity(quantity)
    cleaned_price = validate_price(price, cleaned_type)

    return {
        "symbol": cleaned_symbol,
        "side": cleaned_side,
        "order_type": cleaned_type,
        "quantity": cleaned_quantity,
        "price": cleaned_price,
    }
