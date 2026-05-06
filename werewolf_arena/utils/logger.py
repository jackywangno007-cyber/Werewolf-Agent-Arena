"""Simple logging utilities for the werewolf arena."""

import logging
import sys


def setup_logger(name: str = "werewolf_arena", level: int = logging.INFO) -> logging.Logger:
    """Create a console logger with a consistent format."""
    logger = logging.getLogger(name)
    logger.setLevel(level)

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(level)
        formatter = logging.Formatter(
            "[%(asctime)s] %(levelname)s - %(message)s",
            datefmt="%H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    return logger
