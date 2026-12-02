"""Session logging setup - writes to logs/session_<timestamp>.log and optionally the console.

Each run gets its own file; old session files beyond `max_session_logs` are
deleted so the folder doesn't grow forever.
"""
from __future__ import annotations

import datetime as _dt
import logging
import os
from pathlib import Path

from .config_manager import LoggingConfig

_LOGGER_ROOT = "blind_assist"


def prune_old_logs(log_dir: str, keep: int) -> int:
    """Deletes the oldest session_*.log files so at most `keep` remain. Returns the number deleted."""
    files = sorted(Path(log_dir).glob("session_*.log"), key=lambda p: p.stat().st_mtime)
    excess = files[: max(0, len(files) - keep)]
    removed = 0
    for p in excess:
        try:
            p.unlink()
            removed += 1
        except OSError:
            pass
    return removed


def setup_logger(cfg: LoggingConfig) -> str:
    """Configures the root 'blind_assist' logger. Returns the log file path."""
    os.makedirs(cfg.log_dir, exist_ok=True)
    # keep room for the file this session is about to create
    prune_old_logs(cfg.log_dir, max(0, cfg.max_session_logs - 1))

    timestamp = _dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = os.path.join(cfg.log_dir, f"session_{timestamp}.log")

    logger = logging.getLogger(_LOGGER_ROOT)
    logger.setLevel(getattr(logging, cfg.level.upper(), logging.INFO))
    for h in list(logger.handlers):
        h.close()
    logger.handlers.clear()
    logger.propagate = False

    fmt = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")

    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setFormatter(fmt)
    logger.addHandler(file_handler)

    if cfg.console:
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(fmt)
        logger.addHandler(console_handler)

    return log_path


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(f"{_LOGGER_ROOT}.{name}")
