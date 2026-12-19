import json
import os
from pathlib import Path

APP_NAME = "OpenApps"
APP_DIR = Path(os.getenv("APPDATA", Path.home())) / APP_NAME
CONFIG_PATH = APP_DIR / "config.json"

DEFAULT_CONFIG = {
    "apps": [],
    "theme": "dark",
    "notifications": True,
    "autostart": False,
    "show_monitor": True,
    "check_updates_on_start": True,
    "bg_animation": True,
}


def load_config() -> dict:
    if not CONFIG_PATH.exists():
        return DEFAULT_CONFIG.copy()
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        return {**DEFAULT_CONFIG, **data}
    except (json.JSONDecodeError, OSError):
        return DEFAULT_CONFIG.copy()


def save_config(cfg: dict) -> None:
    APP_DIR.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)