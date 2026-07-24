"""Reusable logger factory. Every module calls get_logger(__name__) so log lines
are consistently formatted and both console + file handlers are configured once."""
from __future__ import annotations
import logging
import sys
from pathlib import Path

from src.config.settings import LOG_DIR, LOG_LEVEL, LOG_FORMAT

_CONFIGURED = False


def _configure_root() -> None:
    global _CONFIGURED
    if _CONFIGURED:
        return
    root = logging.getLogger("supplysense")
    root.setLevel(LOG_LEVEL)

    formatter = logging.Formatter(LOG_FORMAT)

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(formatter)
    root.addHandler(console)

    file_handler = logging.FileHandler(Path(LOG_DIR) / "pipeline.log")
    file_handler.setFormatter(formatter)
    root.addHandler(file_handler)

    _CONFIGURED = True


def get_logger(name: str) -> logging.Logger:
    _configure_root()
    return logging.getLogger(f"supplysense.{name}")
