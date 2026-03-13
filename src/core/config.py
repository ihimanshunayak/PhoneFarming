"""
PhoneFarming - Core Configuration Module

Loads environment variables and provides centralized config for all modules.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# ── Load .env file ──────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(BASE_DIR / ".env")


# ── ADB Configuration ──────────────────────────────────────────
ADB_PATH: str = os.getenv("ADB_PATH", "adb")
ADB_DEFAULT_TIMEOUT: int = int(os.getenv("ADB_DEFAULT_TIMEOUT", "30"))

# ── Redis Configuration ────────────────────────────────────────
REDIS_HOST: str = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT: int = int(os.getenv("REDIS_PORT", "6379"))
REDIS_DB: int = int(os.getenv("REDIS_DB", "0"))
REDIS_PASSWORD: str | None = os.getenv("REDIS_PASSWORD") or None

# ── FastAPI Configuration ──────────────────────────────────────
API_HOST: str = os.getenv("API_HOST", "0.0.0.0")
API_PORT: int = int(os.getenv("API_PORT", "8000"))
API_DEBUG: bool = os.getenv("API_DEBUG", "true").lower() == "true"

# ── JWT Auth ───────────────────────────────────────────────────
JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "change-me")
JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = int(
    os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "60")
)

# ── Worker Configuration ──────────────────────────────────────
MAX_WORKERS: int = int(os.getenv("MAX_WORKERS", "10"))
WORKER_HEARTBEAT_INTERVAL: int = int(os.getenv("WORKER_HEARTBEAT_INTERVAL", "30"))
TASK_TIMEOUT: int = int(os.getenv("TASK_TIMEOUT", "120"))

# ── Vision Configuration ─────────────────────────────────────
TEMPLATE_MATCH_THRESHOLD: float = float(
    os.getenv("TEMPLATE_MATCH_THRESHOLD", "0.85")
)
TESSERACT_CMD: str = os.getenv("TESSERACT_CMD", "tesseract")

# ── Logging Configuration ────────────────────────────────────
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
LOG_DIR: Path = BASE_DIR / os.getenv("LOG_DIR", "logs")

# ── Directories ──────────────────────────────────────────────
SCREENSHOTS_DIR: Path = BASE_DIR / "screenshots"
TEMPLATES_DIR: Path = BASE_DIR / "templates"
DATA_DIR: Path = BASE_DIR / "data"

# Ensure directories exist
for _dir in [LOG_DIR, SCREENSHOTS_DIR, TEMPLATES_DIR, DATA_DIR]:
    _dir.mkdir(parents=True, exist_ok=True)


# ── Config object for structured access ──────────────────────
class _Config:
    """Structured config object returned by load_config()."""

    def __init__(self):
        self.adb_path = ADB_PATH
        self.adb_host = "127.0.0.1"
        self.adb_port = 5037
        self.adb_default_timeout = ADB_DEFAULT_TIMEOUT
        self.api_host = API_HOST
        self.api_port = API_PORT
        self.api_debug = API_DEBUG
        self.jwt_secret = JWT_SECRET_KEY
        self.jwt_algorithm = JWT_ALGORITHM
        self.jwt_access_token_expire_minutes = JWT_ACCESS_TOKEN_EXPIRE_MINUTES
        self.max_workers = MAX_WORKERS
        self.worker_heartbeat_interval = WORKER_HEARTBEAT_INTERVAL
        self.task_timeout = TASK_TIMEOUT
        self.template_match_threshold = TEMPLATE_MATCH_THRESHOLD
        self.tesseract_cmd = TESSERACT_CMD
        self.log_level = LOG_LEVEL
        self.log_dir = LOG_DIR
        self.screenshots_dir = SCREENSHOTS_DIR
        self.templates_dir = TEMPLATES_DIR
        self.data_dir = DATA_DIR


_config_instance: _Config | None = None


def load_config() -> _Config:
    """Load and return the application configuration singleton."""
    global _config_instance
    if _config_instance is None:
        _config_instance = _Config()
    return _config_instance
