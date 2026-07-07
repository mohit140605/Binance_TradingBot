"""
binance_client.py — Pure API / client layer.

Knows nothing about the UI. All console output lives in trading_bot.py.
Raises typed exceptions so the caller can handle each failure mode distinctly.
"""

import logging
import requests

from binance import Client
from binance.enums import (
    FUTURE_ORDER_TYPE_LIMIT,
    FUTURE_ORDER_TYPE_MARKET,
    TIME_IN_FORCE_GTC,
)
from binance.exceptions import BinanceAPIException, BinanceRequestException

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Typed exceptions
# ---------------------------------------------------------------------------

class OrderValidationError(ValueError):
    """Raised when user-supplied order parameters fail local validation."""


class OrderAPIError(RuntimeError):
    """Raised when Binance rejects the order (4xx / 5xx API error)."""

    def __init__(self, message: str, status_code: int | None = None, error_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code


class OrderNetworkError(ConnectionError):
    """Raised when the request cannot reach Binance (timeout, DNS, etc.)."""


# ---------------------------------------------------------------------------
# Client wrapper
# ---------------------------------------------------------------------------

class FuturesClient:
    """
    Thin wrapper around python-binance that:
    - targets the Futures Testnet when testnet=True
    - logs every outbound request and inbound response
    - raises typed exceptions instead of returning None
    """

    TESTNET_FUTURES_URL = "https://testnet.binancefuture.com/fapi"

    def __init__(self, api_key: str, api_secret: str, testnet: bool = True):
        self._client = Client(api_key, api_secret, testnet=testnet)
        if testnet:
            self._client.FUTURES_URL = self.TESTNET_FUTURES_URL
        self.testnet = testnet
        logger.info("FuturesClient initialised (testnet=%s)", testnet)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: float | None = None,
    ) -> dict:
        """
        Place a USDT-M Futures order.

        Parameters
        ----------
        symbol     : e.g. 'BTCUSDT'
        side       : 'BUY' or 'SELL'
        order_type : 'MARKET' or 'LIMIT'
        quantity   : Order size
        price      : Required for LIMIT orders

        Returns
        -------
        Full order-response dict from Binance.

        Raises
        ------
        OrderValidationError  – bad parameters caught before hitting the API
        OrderAPIError         – Binance returned an error response
        OrderNetworkError     – could not reach Binance at all
        """
        self._validate(symbol, side, order_type, quantity, price)

        params = self._build_params(symbol, side, order_type, quantity, price)
        logger.info("REQUEST  place_order | params=%s", params)

        try:
            if order_type == "LIMIT":
                response = self._client.futures_create_order(
                    symbol=symbol,
                    side=side,
                    type=FUTURE_ORDER_TYPE_LIMIT,
                    quantity=quantity,
                    price=price,
                    timeInForce=TIME_IN_FORCE_GTC,
                )
            else:  # MARKET
                response = self._client.futures_create_order(
                    symbol=symbol,
                    side=side,
                    type=FUTURE_ORDER_TYPE_MARKET,
                    quantity=quantity,
                )

        except BinanceAPIException as exc:
            logger.error(
                "API ERROR  place_order | status=%s code=%s msg=%s",
                exc.status_code, exc.code, exc.message,
            )
            raise OrderAPIError(
                str(exc.message), status_code=exc.status_code, error_code=exc.code
            ) from exc

        except (BinanceRequestException, requests.exceptions.ConnectionError,
                requests.exceptions.Timeout, requests.exceptions.RequestException) as exc:
            logger.error("NETWORK ERROR  place_order | %s", exc)
            raise OrderNetworkError(
                f"Could not reach Binance: {exc}"
            ) from exc

        logger.info("RESPONSE place_order | response=%s", response)
        return response

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _validate(
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: float | None,
    ) -> None:
        if not symbol:
            raise OrderValidationError("symbol cannot be empty.")
        if side not in ("BUY", "SELL"):
            raise OrderValidationError(f"side must be BUY or SELL, got '{side}'.")
        if order_type not in ("MARKET", "LIMIT"):
            raise OrderValidationError(
                f"order_type must be MARKET or LIMIT, got '{order_type}'."
            )
        if quantity <= 0:
            raise OrderValidationError(f"quantity must be > 0, got {quantity}.")
        if order_type == "LIMIT" and price is None:
            raise OrderValidationError("price is required for LIMIT orders.")
        if price is not None and price <= 0:
            raise OrderValidationError(f"price must be > 0, got {price}.")

    @staticmethod
    def _build_params(
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: float | None,
    ) -> dict:
        params: dict = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
        }
        if price is not None:
            params["price"] = price
            params["timeInForce"] = TIME_IN_FORCE_GTC
        return params
