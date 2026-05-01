"""bot/client.py

Class-based wrapper around the Binance Futures Testnet API.

Responsibilities
----------------
* Initialise the ``python-binance`` client pointed at the **testnet**.
* Expose one method per order type (market, limit, stop-limit).
* Log every request/response cycle and surface Binance error codes cleanly.
* Keep zero business logic here — validation lives in ``bot/validators.py``.
"""

from __future__ import annotations

import os
from typing import Optional

from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceRequestException
from dotenv import load_dotenv

from bot.logger import get_logger, log_exception, log_request, log_response

# ── Module-level logger ───────────────────────────────────────────────────────

log = get_logger(__name__)

# ── Load environment variables from .env ──────────────────────────────────────

load_dotenv()


# ── BinanceFuturesClient ──────────────────────────────────────────────────────


class BinanceFuturesClient:
    """A thin, testnet-aware wrapper for Binance USDT-M Futures order placement.

    The client is stateless between calls; each method builds its own request
    payload and handles exceptions independently so failures are isolated.

    Attributes:
        _client: Underlying :class:`binance.client.Client` instance.

    Example::

        from bot.client import BinanceFuturesClient
        trader = BinanceFuturesClient()
        order = trader.place_market_order("BTCUSDT", "BUY", 0.001)
    """

    # Binance testnet futures base URL (USDT-M)
    _FUTURES_TESTNET_URL = "https://testnet.binancefuture.com"

    def __init__(self) -> None:
        """Initialise the Binance client using credentials from the environment.

        Raises:
            EnvironmentError: If ``BINANCE_API_KEY`` or ``BINANCE_API_SECRET``
                are not set in the environment / ``.env`` file.
        """
        api_key = os.getenv("BINANCE_API_KEY")
        api_secret = os.getenv("BINANCE_API_SECRET")

        if not api_key or not api_secret:
            raise EnvironmentError(
                "BINANCE_API_KEY and BINANCE_API_SECRET must be set in your .env file. "
                "Copy .env.example → .env and fill in your testnet credentials."
            )

        # testnet=True routes the client to the futures testnet endpoints.
        self._client = Client(
            api_key=api_key,
            api_secret=api_secret,
            testnet=True,
        )
        # Override the futures base URL explicitly for USDT-M testnet.
        self._client.FUTURES_URL = self._FUTURES_TESTNET_URL + "/fapi"
        log.info("BinanceFuturesClient initialised (testnet=True).")

    # ── Public order methods ──────────────────────────────────────────────────

    def place_market_order(
        self, symbol: str, side: str, quantity: float
    ) -> Optional[dict]:
        """Submit a MARKET order to the futures testnet.

        Args:
            symbol: Trading pair, e.g. ``"BTCUSDT"``.
            side: ``"BUY"`` or ``"SELL"``.
            quantity: Contract quantity to trade.

        Returns:
            Raw order response dictionary from Binance, or ``None`` on failure.

        Raises:
            BinanceAPIException: Re-raised after logging (caller decides UX).
        """
        endpoint = "place_market_order"
        params = {
            "symbol": symbol,
            "side": side,
            "type": Client.FUTURE_ORDER_TYPE_MARKET,
            "quantity": quantity,
        }
        log_request(log, endpoint, params)

        try:
            response = self._client.futures_create_order(**params)
            log_response(log, endpoint, response)
            return response
        except (BinanceAPIException, BinanceRequestException) as exc:
            log_exception(log, endpoint, exc)
            raise

    def place_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
        time_in_force: str = "GTC",
    ) -> Optional[dict]:
        """Submit a LIMIT order to the futures testnet.

        Args:
            symbol: Trading pair, e.g. ``"ETHUSDT"``.
            side: ``"BUY"`` or ``"SELL"``.
            quantity: Contract quantity to trade.
            price: Limit price at which the order should fill.
            time_in_force: Binance TIF policy. Defaults to ``"GTC"`` (Good Till Cancelled).

        Returns:
            Raw order response dictionary from Binance, or ``None`` on failure.
        """
        endpoint = "place_limit_order"
        params = {
            "symbol": symbol,
            "side": side,
            "type": Client.FUTURE_ORDER_TYPE_LIMIT,
            "quantity": quantity,
            "price": price,
            "timeInForce": time_in_force,
        }
        log_request(log, endpoint, params)

        try:
            response = self._client.futures_create_order(**params)
            log_response(log, endpoint, response)
            return response
        except (BinanceAPIException, BinanceRequestException) as exc:
            log_exception(log, endpoint, exc)
            raise

    def place_stop_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
        stop_price: float,
        time_in_force: str = "GTC",
    ) -> Optional[dict]:
        """Submit a STOP_LIMIT order to the futures testnet.

        A stop-limit order triggers a limit order when ``stop_price`` is
        reached; the limit order then attempts to fill at ``price``.

        Args:
            symbol: Trading pair, e.g. ``"SOLUSDT"``.
            side: ``"BUY"`` or ``"SELL"``.
            quantity: Contract quantity to trade.
            price: The limit price applied once the stop triggers.
            stop_price: The trigger price for activating the limit leg.
            time_in_force: Binance TIF policy. Defaults to ``"GTC"``.

        Returns:
            Raw order response dictionary from Binance, or ``None`` on failure.
        """
        endpoint = "place_stop_limit_order"
        params = {
            "symbol": symbol,
            "side": side,
            "type": "STOP_LIMIT",          # Binance futures STOP type = stop-limit
            "quantity": quantity,
            "price": price,
            "stopPrice": stop_price,
            "timeInForce": time_in_force,
        }
        log_request(log, endpoint, params)

        try:
            response = self._client.futures_create_order(**params)
            log_response(log, endpoint, response)
            return response
        except (BinanceAPIException, BinanceRequestException) as exc:
            log_exception(log, endpoint, exc)
            raise

    def get_account_balance(self) -> list[dict]:
        """Fetch the futures account balance for all non-zero assets.

        Returns:
            List of asset balance dictionaries.
        """
        endpoint = "get_account_balance"
        log_request(log, endpoint, {})
        try:
            response = self._client.futures_account_balance()
            log_response(log, endpoint, {"count": len(response)})
            return response
        except (BinanceAPIException, BinanceRequestException) as exc:
            log_exception(log, endpoint, exc)
            raise
