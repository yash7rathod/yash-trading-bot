"""
Binance Futures Testnet client initialisation.

Loads API credentials from environment variables (via python-dotenv),
constructs a :class:`binance.client.Client` pointed at the USDT-M
Futures Testnet, and exposes a single factory function for the rest of
the application to use.
"""

from __future__ import annotations

import os

from binance.client import Client
from binance.exceptions import BinanceAPIException
from dotenv import load_dotenv

from bot.logging_config import get_logger

logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# Testnet base URLs (overrides the default production endpoints)
# ---------------------------------------------------------------------------
FUTURES_TESTNET_BASE_URL: str = "https://testnet.binancefuture.com"


def _load_credentials() -> tuple[str, str]:
    """
    Load API key and secret from environment variables.

    Reads ``.env`` from the project root (if present) via
    :func:`dotenv.load_dotenv`, then reads ``BINANCE_API_KEY`` and
    ``BINANCE_API_SECRET`` from the environment.

    Returns:
        A tuple of ``(api_key, api_secret)``.

    Raises:
        EnvironmentError: If either variable is missing or empty.
    """
    # Load .env file from the project root (two levels up from this file)
    dotenv_path: str = os.path.join(
        os.path.dirname(os.path.dirname(__file__)), ".env"
    )
    load_dotenv(dotenv_path=dotenv_path, override=False)

    api_key: str | None = os.getenv("BINANCE_API_KEY")
    api_secret: str | None = os.getenv("BINANCE_API_SECRET")

    if not api_key:
        raise EnvironmentError(
            "BINANCE_API_KEY is not set. "
            "Copy .env.example to .env and fill in your testnet credentials."
        )
    if not api_secret:
        raise EnvironmentError(
            "BINANCE_API_SECRET is not set. "
            "Copy .env.example to .env and fill in your testnet credentials."
        )

    logger.debug("API credentials loaded successfully.")
    return api_key, api_secret


def create_client() -> Client:
    """
    Create and return a :class:`binance.client.Client` configured for
    the Binance Futures Testnet (USDT-M).

    The client's ``futures_coin_order`` and related futures endpoints
    will be directed to ``https://testnet.binancefuture.com``.

    Returns:
        An authenticated Binance client instance.

    Raises:
        EnvironmentError: If API credentials are missing (see
            :func:`_load_credentials`).
        BinanceAPIException: If the Binance API rejects the credentials
            during the optional connectivity test.
        Exception: On unexpected network or initialisation failures.
    """
    logger.info("Initialising Binance Futures Testnet client...")

    api_key, api_secret = _load_credentials()

    try:
        client: Client = Client(
            api_key=api_key,
            api_secret=api_secret,
            testnet=True,   # Redirects futures endpoints to the testnet base URL
        )

        # Override the futures base URL explicitly for extra safety
        client.FUTURES_URL = FUTURES_TESTNET_BASE_URL + "/fapi"
        client.FUTURES_TESTNET_URL = FUTURES_TESTNET_BASE_URL + "/fapi"

        logger.info(
            "Binance Futures Testnet client initialised. Base URL: %s",
            FUTURES_TESTNET_BASE_URL,
        )
        return client

    except BinanceAPIException as exc:
        logger.error(
            "Binance API error during client initialisation: %s (code=%s)",
            exc.message,
            exc.code,
        )
        raise
    except Exception as exc:
        logger.error(
            "Unexpected error while creating Binance client: %s", str(exc)
        )
        raise
