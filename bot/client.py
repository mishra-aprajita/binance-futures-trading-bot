"""
Low-level Binance USDT-M Futures Testnet REST client.

Handles authentication (HMAC-SHA256), request signing, HTTP execution,
and structured error reporting. All public methods return the parsed JSON
response dict on success and raise BinanceAPIError on failure.
"""

from __future__ import annotations

import hashlib
import hmac
import time
import urllib.parse
from typing import Any

import httpx

from bot.logging_config import get_logger

logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
FUTURES_TESTNET_BASE = "https://testnet.binancefuture.com"
ORDER_ENDPOINT = "/fapi/v1/order"
ACCOUNT_ENDPOINT = "/fapi/v2/account"
PING_ENDPOINT = "/fapi/v1/ping"
TIME_ENDPOINT = "/fapi/v1/time"

DEFAULT_TIMEOUT = 10  # seconds


# ---------------------------------------------------------------------------
# Custom exceptions
# ---------------------------------------------------------------------------
class BinanceAPIError(Exception):
    """Raised when Binance returns a non-2xx response or an error code in JSON."""

    def __init__(self, message: str, code: int | None = None, http_status: int | None = None):
        super().__init__(message)
        self.code = code
        self.http_status = http_status

    def __str__(self) -> str:
        parts = [super().__str__()]
        if self.code is not None:
            parts.append(f"(Binance error code: {self.code})")
        if self.http_status is not None:
            parts.append(f"[HTTP {self.http_status}]")
        return " ".join(parts)


class BinanceNetworkError(Exception):
    """Raised on connection/timeout failures."""


# ---------------------------------------------------------------------------
# Client
# ---------------------------------------------------------------------------
class BinanceFuturesClient:
    """
    Thin authenticated HTTP client for Binance USDT-M Futures Testnet.

    Args:
        api_key:    Binance Testnet API key.
        api_secret: Binance Testnet API secret.
        timeout:    HTTP request timeout in seconds.
    """

    def __init__(self, api_key: str, api_secret: str, timeout: int = DEFAULT_TIMEOUT):
        if not api_key or not api_secret:
            raise ValueError("API key and secret must not be empty.")
        self._api_key = api_key
        self._api_secret = api_secret
        self._timeout = timeout
        self._base_url = FUTURES_TESTNET_BASE
        self._session = httpx.Client(
            base_url=self._base_url,
            headers={
                "X-MBX-APIKEY": self._api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            },
            timeout=self._timeout,
        )
        logger.debug("BinanceFuturesClient initialised (base_url=%s)", self._base_url)

    # ------------------------------------------------------------------
    # Public helpers
    # ------------------------------------------------------------------

    def ping(self) -> bool:
        """Return True if the exchange is reachable."""
        try:
            resp = self._session.get(PING_ENDPOINT)
            resp.raise_for_status()
            logger.debug("Ping OK")
            return True
        except (httpx.RequestError, httpx.HTTPStatusError) as exc:
            logger.warning("Ping failed: %s", exc)
            return False

    def get_server_time(self) -> int:
        """Return the exchange server time as a Unix millisecond timestamp."""
        data = self._get(TIME_ENDPOINT, signed=False)
        return int(data["serverTime"])

    # ------------------------------------------------------------------
    # Order methods
    # ------------------------------------------------------------------

    def place_order(self, params: dict[str, Any]) -> dict[str, Any]:
        """
        POST a new order to /fapi/v1/order.

        Args:
            params: Dict of order parameters (symbol, side, type, etc.).

        Returns:
            Parsed order response from Binance.
        """
        logger.info("Placing order: %s", params)
        response = self._post(ORDER_ENDPOINT, params)
        logger.info("Order response: %s", response)
        return response

    # ------------------------------------------------------------------
    # Internal HTTP helpers
    # ------------------------------------------------------------------

    def _sign(self, query_string: str) -> str:
        """Return the HMAC-SHA256 hex signature for the given query string."""
        return hmac.new(
            self._api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    def _timestamp(self) -> int:
        """Return current UTC time in milliseconds."""
        return int(time.time() * 1000)

    def _get(self, endpoint: str, params: dict | None = None, signed: bool = True) -> dict:
        params = params or {}
        if signed:
            params["timestamp"] = self._timestamp()
            query = urllib.parse.urlencode(params)
            params["signature"] = self._sign(query)

        logger.debug("GET %s params=%s", endpoint, params)
        try:
            resp = self._session.get(endpoint, params=params)
        except httpx.TimeoutException as exc:
            raise BinanceNetworkError(f"Request timed out: {exc}") from exc
        except httpx.RequestError as exc:
            raise BinanceNetworkError(f"Network error: {exc}") from exc

        return self._handle_response(resp)

    def _post(self, endpoint: str, data: dict | None = None) -> dict:
        data = data or {}
        data["timestamp"] = self._timestamp()
        query = urllib.parse.urlencode(data)
        data["signature"] = self._sign(query)

        logger.debug("POST %s data=%s", endpoint, data)
        try:
            resp = self._session.post(endpoint, data=data)
        except httpx.TimeoutException as exc:
            raise BinanceNetworkError(f"Request timed out: {exc}") from exc
        except httpx.RequestError as exc:
            raise BinanceNetworkError(f"Network error: {exc}") from exc

        return self._handle_response(resp)

    def _handle_response(self, response: httpx.Response) -> dict:
        """Parse the response, raising BinanceAPIError on API-level errors."""
        logger.debug("HTTP %s %s", response.status_code, response.url)
        try:
            body = response.json()
        except Exception:
            body = {}

        # Binance embeds errors in 4xx responses with {"code": ..., "msg": ...}
        if isinstance(body, dict) and "code" in body and body["code"] != 200:
            code = body.get("code")
            msg = body.get("msg", "Unknown error")
            logger.error("Binance API error %s: %s", code, msg)
            raise BinanceAPIError(msg, code=code, http_status=response.status_code)

        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            logger.error("HTTP error: %s", exc)
            raise BinanceAPIError(
                str(exc), http_status=response.status_code
            ) from exc

        return body

    def close(self) -> None:
        """Close the underlying HTTP session."""
        self._session.close()

    # Context-manager support
    def __enter__(self) -> "BinanceFuturesClient":
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()
