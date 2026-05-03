"""
Order construction and execution logic for Binance USDT-M Futures.

This module is intentionally decoupled from the CLI — it receives already-
validated parameters and delegates network I/O to BinanceFuturesClient.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from bot.client import BinanceFuturesClient
from bot.logging_config import get_logger

logger = get_logger(__name__)


# ---------------------------------------------------------------------------
# Result dataclass
# ---------------------------------------------------------------------------
@dataclass
class OrderResult:
    """Structured representation of a Binance order response."""

    success: bool
    order_id: int | None = None
    client_order_id: str | None = None
    symbol: str | None = None
    side: str | None = None
    order_type: str | None = None
    status: str | None = None
    price: str | None = None
    avg_price: str | None = None
    orig_qty: str | None = None
    executed_qty: str | None = None
    time_in_force: str | None = None
    raw: dict[str, Any] = field(default_factory=dict)
    error_message: str | None = None

    @classmethod
    def from_response(cls, data: dict[str, Any]) -> "OrderResult":
        """Build an OrderResult from a successful Binance API response dict."""
        return cls(
            success=True,
            order_id=data.get("orderId"),
            client_order_id=data.get("clientOrderId"),
            symbol=data.get("symbol"),
            side=data.get("side"),
            order_type=data.get("type"),
            status=data.get("status"),
            price=data.get("price"),
            avg_price=data.get("avgPrice"),
            orig_qty=data.get("origQty"),
            executed_qty=data.get("executedQty"),
            time_in_force=data.get("timeInForce"),
            raw=data,
        )

    @classmethod
    def from_error(cls, message: str) -> "OrderResult":
        """Build a failed OrderResult carrying an error message."""
        return cls(success=False, error_message=message)


# ---------------------------------------------------------------------------
# Order builders
# ---------------------------------------------------------------------------

def _build_market_order(symbol: str, side: str, quantity: float) -> dict[str, Any]:
    return {
        "symbol": symbol,
        "side": side,
        "type": "MARKET",
        "quantity": quantity,
    }


def _build_limit_order(
    symbol: str, side: str, quantity: float, price: float
) -> dict[str, Any]:
    return {
        "symbol": symbol,
        "side": side,
        "type": "LIMIT",
        "quantity": quantity,
        "price": price,
        "timeInForce": "GTC",  # Good-Till-Cancelled
    }


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def place_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: float | None = None,
) -> OrderResult:
    """
    Construct and submit a MARKET or LIMIT order.

    Args:
        client:     Authenticated BinanceFuturesClient instance.
        symbol:     Trading pair (e.g. BTCUSDT).
        side:       BUY or SELL.
        order_type: MARKET or LIMIT.
        quantity:   Order quantity.
        price:      Required for LIMIT orders; ignored for MARKET.

    Returns:
        OrderResult with success flag and parsed fields.
    """
    order_type = order_type.upper()
    side = side.upper()

    if order_type == "MARKET":
        params = _build_market_order(symbol, side, quantity)
    elif order_type == "LIMIT":
        if price is None:
            return OrderResult.from_error("Price is required for LIMIT orders.")
        params = _build_limit_order(symbol, side, quantity, price)
    else:
        return OrderResult.from_error(f"Unsupported order type: {order_type}")

    logger.info(
        "Submitting %s %s order — symbol=%s qty=%s price=%s",
        side, order_type, symbol, quantity, price,
    )

    try:
        response = client.place_order(params)
        result = OrderResult.from_response(response)
        logger.info(
            "Order placed successfully — orderId=%s status=%s",
            result.order_id, result.status,
        )
        return result

    except Exception as exc:  # BinanceAPIError, BinanceNetworkError, etc.
        logger.error("Failed to place order: %s", exc, exc_info=True)
        return OrderResult.from_error(str(exc))
