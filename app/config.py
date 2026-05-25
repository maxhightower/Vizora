from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
IMAGES_DIR = DATA_DIR / "images"
DB_PATH = DATA_DIR / "vizora.db"
# Persistent Chromium profile so logins survive between sessions.
BROWSER_PROFILE_DIR = DATA_DIR / "browser-profile"
STATIC_DIR = BASE_DIR / "static"


def ensure_dirs() -> None:
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    BROWSER_PROFILE_DIR.mkdir(parents=True, exist_ok=True)
