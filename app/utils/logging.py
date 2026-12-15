"""Reusable application logging utilities.

Sets up a rotating file handler writing to the configured logs directory
plus a console handler. Safe to call multiple times (idempotent).
"""

from __future__ import annotations

import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path

_DEFAULT_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

_configured = False


def setup_logging(logs_dir: Path, level: str | None = None) -> logging.Logger:
    """Configure the root logger and return the ``nexa`` logger.

    Args:
        logs_dir: Directory where ``nexa.log`` is written.
        level: Optional override (e.g. ``NEXA_LOG_LEVEL`` env var or "DEBUG").

    Returns:
        The configured ``nexa`` logger.
    """
    global _configured

    if level is None:
        level = os.environ.get("NEXA_LOG_LEVEL", "INFO")

    numeric_level = getattr(logging, level.upper(), logging.INFO)
    if not isinstance(numeric_level, int):
        numeric_level = logging.INFO

    logs_dir.mkdir(parents=True, exist_ok=True)
    log_file = logs_dir / "nexa.log"

    root = logging.getLogger()
    if not _configured:
        root.setLevel(numeric_level)

        formatter = logging.Formatter(_DEFAULT_FORMAT, datefmt=_DATE_FORMAT)

        file_handler = RotatingFileHandler(
            log_file, maxBytes=2_000_000, backupCount=3, encoding="utf-8"
        )
        file_handler.setFormatter(formatter)
        root.addHandler(file_handler)

        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        root.addHandler(console_handler)

        _configured = True
    else:
        root.setLevel(numeric_level)

    logger = logging.getLogger("nexa")
    logger.info("Logging initialized -> %s", log_file)
    return logger


def get_logger(name: str = "nexa") -> logging.Logger:
    """Return a child logger under the ``nexa`` namespace."""
    return logging.getLogger(f"nexa.{name}" if name != "nexa" else "nexa")
