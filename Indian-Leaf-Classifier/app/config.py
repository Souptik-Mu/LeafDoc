import os
from typing import Final

HOST: Final[str] = "0.0.0.0"
PORT: Final[int] = 8001
LOG_LEVEL: Final[str] = "info"

APP_TITLE: Final[str] = "Indian Leaf ML Service"

SERVICE_KEY: Final[str] = os.getenv("INDIAN_LEAF_ML_SERVICE_KEY", "")

if not SERVICE_KEY:
    raise RuntimeError(
        "INDIAN_LEAF_ML_SERVICE_KEY environment variable is not set"
    )

ALLOWED_TYPES: Final[set[str]] = {
    "image/jpeg",
    "image/png",
}

MAX_FILE_SIZE: Final[int] = 2 * 1024 * 1024
