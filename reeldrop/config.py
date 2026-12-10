import os
import sys
from pathlib import Path

APP_NAME = "ReelDrop"
APP_VERSION = "1.0.0-rc.1"
APP_SLOGAN = "YOUR MEDIA. YOUR CONTROL."

WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 820

ROOT = Path(__file__).resolve().parent.parent

RESOURCE_ROOT = Path(
    getattr(sys, "_MEIPASS", ROOT)
)

APP_DATA = Path(
    os.environ.get(
        "LOCALAPPDATA",
        Path.home() / ".local" / "share"
    )
) / APP_NAME

ENGINE_DIR = APP_DATA / "engine"
LOG_DIR = APP_DATA / "logs"
DATABASE_PATH = APP_DATA / "history.db"

DEFAULT_DOWNLOAD_DIR = (
    Path.home() / "Downloads" / APP_NAME
)

DEFAULT_ENGINE_VERSION = "2026.12.06"

ALLOWED_MEDIA_EXTENSIONS = {
    ".mp4", ".mp3", ".jpg",
    ".jpeg", ".png", ".webp"
}

DEFAULTS = {
    "folder": str(DEFAULT_DOWNLOAD_DIR),
    "format": "MP4",
    "quality": "Avtomatik",
    "bitrate": 192,
    "theme": "Dark",
    "clipboard": True,
    "auto_analyze": False,
    "notifications": True,
    "auto_queue": True,
}

for directory in (
    APP_DATA,
    ENGINE_DIR,
    LOG_DIR,
):
    directory.mkdir(
        parents=True,
        exist_ok=True
    )