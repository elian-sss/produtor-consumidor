"""Logger colorido baseado em rich, com prefixo do papel."""

from __future__ import annotations

import logging
import sys

from rich.console import Console
from rich.logging import RichHandler

# Garante UTF-8 no stdout/stderr — necessário no Windows para emojis/acentos.
for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass


def get_logger(role: str, color: str = "white") -> logging.Logger:
    console = Console(force_terminal=True, legacy_windows=False)
    handler = RichHandler(
        console=console,
        show_time=True,
        show_level=False,
        show_path=False,
        markup=True,
        rich_tracebacks=True,
    )
    handler.setFormatter(logging.Formatter(f"[{color}]\\[{role}][/{color}] %(message)s"))

    logger = logging.getLogger(role)
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    logger.addHandler(handler)
    logger.propagate = False
    return logger
