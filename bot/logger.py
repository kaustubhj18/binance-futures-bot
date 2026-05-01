"""bot/logger.py

Configures structured logging for the trading bot.

Every API request/response cycle and exception is recorded to
``bot_activity.log`` with ISO-8601 timestamps so that audits are trivial.
"""

import logging
import sys
from pathlib import Path

# ── Constants ─────────────────────────────────────────────────────────────────

LOG_FILE = Path("bot_activity.log")
LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
DATE_FORMAT = "%Y-%m-%dT%H:%M:%S"


# ── Public factory ────────────────────────────────────────────────────────────


def get_logger(name: str) -> logging.Logger:
    """Return a named logger wired to both the log file and stdout.

    Args:
        name: Typically ``__name__`` of the calling module.

    Returns:
        A configured :class:`logging.Logger` instance.

    Example::

        from bot.logger import get_logger
        log = get_logger(__name__)
        log.info("Order submitted")
    """
    logger = logging.getLogger(name)

    # Guard: only attach handlers once per logger name.
    if logger.handlers:
        return logger

    logger.setLevel(logging.DEBUG)

    formatter = logging.Formatter(fmt=LOG_FORMAT, datefmt=DATE_FORMAT)

    # ── File handler (full DEBUG trace) ──────────────────────────────────────
    file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    # ── Stream handler (INFO and above → stdout) ──────────────────────────────
    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setLevel(logging.INFO)
    stream_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(stream_handler)

    return logger


# ── Request / Response cycle helpers ─────────────────────────────────────────


def log_request(logger: logging.Logger, endpoint: str, params: dict) -> None:
    """Log an outgoing API request.

    Args:
        logger: The logger instance to write to.
        endpoint: Human-readable name of the API operation (e.g. ``"place_market_order"``).
        params: Dictionary of parameters being sent to the exchange.
    """
    logger.debug("REQUEST  ► %s | params=%s", endpoint, params)


def log_response(logger: logging.Logger, endpoint: str, response: dict) -> None:
    """Log a successful API response.

    Args:
        logger: The logger instance to write to.
        endpoint: Human-readable name of the API operation.
        response: Raw response dictionary returned by the exchange.
    """
    logger.debug("RESPONSE ◄ %s | response=%s", endpoint, response)


def log_exception(
    logger: logging.Logger, endpoint: str, exc: Exception
) -> None:
    """Log an API exception with its full Binance error code.

    Binance exceptions carry a ``status_code`` and ``message`` attribute;
    this helper surfaces both so that log searches on error codes work.

    Args:
        logger: The logger instance to write to.
        endpoint: Human-readable name of the API operation that failed.
        exc: The caught exception (any type).
    """
    status_code = getattr(exc, "status_code", "N/A")
    message = getattr(exc, "message", str(exc))
    logger.error(
        "EXCEPTION ✖ %s | status_code=%s | message=%s",
        endpoint,
        status_code,
        message,
        exc_info=True,
    )
