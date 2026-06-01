"""
Centralized logging configuration for the Trading Bot.

Sets up a dual-handler logger that writes to both a rotating file
(logs/trading_bot.log) and the console (stdout).  Every log record
includes an ISO-8601 timestamp, log level, module name, and message.
"""

import logging
import os
from logging.handlers import RotatingFileHandler

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
LOG_DIR: str = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
LOG_FILE: str = os.path.join(LOG_DIR, "trading_bot.log")
LOG_FORMAT: str = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
DATE_FORMAT: str = "%Y-%m-%dT%H:%M:%S"
MAX_BYTES: int = 5 * 1024 * 1024   # 5 MB per log file
BACKUP_COUNT: int = 5               # keep up to 5 rotated files


def setup_logging(level: int = logging.DEBUG) -> logging.Logger:
    """
    Configure and return the root 'trading_bot' logger.

    Creates the logs/ directory if it does not exist, attaches a
    RotatingFileHandler and a StreamHandler (console), and applies a
    consistent formatter to both.

    Args:
        level: Logging level to apply to all handlers.
               Defaults to ``logging.DEBUG``.

    Returns:
        A fully configured :class:`logging.Logger` instance named
        ``'trading_bot'``.
    """
    # Ensure the logs directory exists
    os.makedirs(LOG_DIR, exist_ok=True)

    logger: logging.Logger = logging.getLogger("trading_bot")

    # Avoid adding duplicate handlers if this function is called more than once
    if logger.handlers:
        return logger

    logger.setLevel(level)
    formatter = logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT)

    # --- Rotating file handler -------------------------------------------
    file_handler = RotatingFileHandler(
        LOG_FILE,
        maxBytes=MAX_BYTES,
        backupCount=BACKUP_COUNT,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    # --- Console (stream) handler ----------------------------------------
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


def get_logger(name: str) -> logging.Logger:
    """
    Return a child logger under the 'trading_bot' namespace.

    Call :func:`setup_logging` once at application start-up, then use
    this helper in every module to obtain a named child logger.

    Args:
        name: Suffix appended to ``'trading_bot.'``.  Typically
              ``__name__`` of the calling module.

    Returns:
        A :class:`logging.Logger` child instance.
    """
    return logging.getLogger(f"trading_bot.{name}")
