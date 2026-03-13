"""
PhoneFarming - Application Entry Point (T077)

Main startup script for the PhoneFarming master controller.
"""

from __future__ import annotations

import argparse
import logging
import sys
import uvicorn

from src.core.config import load_config
from src.monitoring.log_setup import setup_logging


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="PhoneFarming — Android Device Farm Automation",
    )
    parser.add_argument(
        "--host", default=None,
        help="API bind host (default: from config or 0.0.0.0)",
    )
    parser.add_argument(
        "--port", type=int, default=None,
        help="API bind port (default: from config or 8000)",
    )
    parser.add_argument(
        "--log-level", default=None,
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Log level",
    )
    parser.add_argument(
        "--workers", type=int, default=1,
        help="Number of Uvicorn workers",
    )
    parser.add_argument(
        "--reload", action="store_true",
        help="Enable auto-reload for development",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = load_config()

    host = args.host or config.api_host
    port = args.port or config.api_port
    level = args.log_level or config.log_level

    setup_logging(level=level)
    logger = logging.getLogger(__name__)

    logger.info("=" * 60)
    logger.info("  PhoneFarming Master Controller")
    logger.info("  API: http://%s:%d", host, port)
    logger.info("  ADB: %s:%d", config.adb_host, config.adb_port)
    logger.info("  Log Level: %s", level)
    logger.info("=" * 60)

    uvicorn.run(
        "src.api.app:app",
        host=host,
        port=port,
        workers=args.workers,
        reload=args.reload,
        log_level=level.lower(),
    )


if __name__ == "__main__":
    main()
