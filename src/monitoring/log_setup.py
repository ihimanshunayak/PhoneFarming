"""
PhoneFarming - Structured Logging Setup (T071-T072)

Configures logging with structured JSON output, file rotation,
and colored console output.
"""

from __future__ import annotations

import json
import logging
import logging.handlers
import os
import sys
import time
from pathlib import Path
from typing import Optional


class JsonFormatter(logging.Formatter):
    """Structured JSON log formatter for machine-readable logs."""

    def format(self, record: logging.LogRecord) -> str:
        log_entry = {
            "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }

        if record.exc_info and record.exc_info[1]:
            log_entry["exception"] = {
                "type": record.exc_info[0].__name__ if record.exc_info[0] else "",
                "message": str(record.exc_info[1]),
            }

        # Extra fields
        for key in ("device", "task_id", "worker_id"):
            if hasattr(record, key):
                log_entry[key] = getattr(record, key)

        return json.dumps(log_entry)


class ColoredFormatter(logging.Formatter):
    """Console formatter with ANSI colors."""

    COLORS = {
        "DEBUG": "\033[36m",     # cyan
        "INFO": "\033[32m",      # green
        "WARNING": "\033[33m",   # yellow
        "ERROR": "\033[31m",     # red
        "CRITICAL": "\033[41m",  # red bg
    }
    RESET = "\033[0m"

    def format(self, record: logging.LogRecord) -> str:
        color = self.COLORS.get(record.levelname, "")
        timestamp = self.formatTime(record, "%H:%M:%S")
        level = f"{color}{record.levelname:8s}{self.RESET}"
        name = f"\033[90m{record.name}\033[0m"
        msg = record.getMessage()

        # Extra context
        extras = []
        if hasattr(record, "device"):
            extras.append(f"device={record.device}")
        if hasattr(record, "task_id"):
            extras.append(f"task={record.task_id}")
        ctx = f" [{', '.join(extras)}]" if extras else ""

        formatted = f"{timestamp} {level} {name}{ctx}  {msg}"

        if record.exc_info and record.exc_info[1]:
            formatted += f"\n{self.formatException(record.exc_info)}"

        return formatted


def setup_logging(
    level: str = "INFO",
    log_dir: str = "logs",
    json_logs: bool = True,
    max_bytes: int = 10 * 1024 * 1024,  # 10 MB
    backup_count: int = 5,
) -> None:
    """
    Configure application-wide logging.

    Creates:
        - Console handler (colored)
        - File handler with rotation (plain text)
        - JSON file handler with rotation (structured)

    Args:
        level: Log level (DEBUG, INFO, WARNING, ERROR).
        log_dir: Directory for log files.
        json_logs: Whether to create JSON log files.
        max_bytes: Max file size before rotation.
        backup_count: Number of rotated files to keep.
    """
    log_path = Path(log_dir)
    log_path.mkdir(parents=True, exist_ok=True)

    root = logging.getLogger()
    root.setLevel(getattr(logging, level.upper(), logging.INFO))

    # Remove existing handlers
    root.handlers.clear()

    # Console handler (colored)
    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(ColoredFormatter())
    console.setLevel(logging.DEBUG)
    root.addHandler(console)

    # File handler (plain text, rotating)
    file_handler = logging.handlers.RotatingFileHandler(
        log_path / "phonefarm.log",
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding="utf-8",
    )
    file_handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)-8s %(name)s  %(message)s")
    )
    file_handler.setLevel(logging.DEBUG)
    root.addHandler(file_handler)

    # JSON file handler (structured, rotating)
    if json_logs:
        json_handler = logging.handlers.RotatingFileHandler(
            log_path / "phonefarm.json.log",
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding="utf-8",
        )
        json_handler.setFormatter(JsonFormatter())
        json_handler.setLevel(logging.DEBUG)
        root.addHandler(json_handler)

    # Suppress noisy third-party loggers
    for lib in ("urllib3", "asyncio", "websockets"):
        logging.getLogger(lib).setLevel(logging.WARNING)

    logging.info("Logging initialized (level=%s, dir=%s)", level, log_dir)
