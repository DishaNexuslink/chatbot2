"""Minimal logging helpers: console logging + trace helper.

Usage:
    from placeflow.utils.logger import configure_logging, get_logger, log_and_trace
    configure_logging()  # call once at process start
"""

import logging
import os
from typing import Any

_configured = False


def configure_logging(level: str | None = None, file_path: str | None = None) -> None:
    """
    Configure logging once.
    - level: "DEBUG" | "INFO" | "WARNING" | "ERROR" | "CRITICAL"
             (default from PLACEFLOW_LOG_LEVEL env or INFO)
    - file_path: optional log file path (or PLACEFLOW_LOG_FILE env).
                 If not provided, logs go to console only.
    """
    global _configured
    if _configured:
        return

    level_name = (level or os.getenv("PLACEFLOW_LOG_LEVEL") or "INFO").upper()
    log_level = getattr(logging, level_name, logging.INFO)

    logging.basicConfig(
        level=log_level,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_env = os.getenv("PLACEFLOW_LOG_FILE")
    if file_path or file_env:
        path = file_path or file_env
        try:
            fh = logging.FileHandler(path, encoding="utf-8")
            fh.setLevel(log_level)
            fh.setFormatter(logging.Formatter(
                "%(asctime)s %(levelname)s [%(name)s] %(message)s",
                "%Y-%m-%d %H:%M:%S",
            ))
            logging.getLogger().addHandler(fh)
        except Exception as exc:
            logging.getLogger(__name__).warning(f"could not attach file handler: {exc}")

    _configured = True


def get_logger(name: str) -> logging.Logger:
    """Return a module/node logger."""
    return logging.getLogger(name)


def log_and_trace(state: Any, node: str, message: str, level: str = "INFO", **extra: Any) -> None:
    """
    Append to state's trace and emit a log record.
    - state: should have .add_trace(node, message) OR a .trace list
    - node: node name for clarity in logs/trace
    - message: event text
    - level: log level name
    - extra: optional key/values included in the log line
    """
    # Trace (best-effort)
    try:
        state.add_trace(node, message)
    except Exception:
        try:
            state.trace.append(f"{node}: {message}")
        except Exception:
            pass

    # Log
    logger = get_logger(node)
    lvl = getattr(logging, level.upper(), logging.INFO)
    if extra:
        logger.log(lvl, f"{message} | {extra}")
    else:
        logger.log(lvl, message)
