import json
import sys
from pathlib import Path

APP_NAME = "OpenApps"


def get_app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent / "config"
    return Path(__file__).resolve().parents[2] / "config"


APP_DIR = get_app_dir()
CONFIG_PATH = APP_DIR / "config.json"

DEFAULT_CONFIG = {
    "apps": [],
    "scenarios": [],
    "theme": "dark",
    "custom_themes": {},
    "notifications": True,
    "autostart": False,
    "show_monitor": True,
    "check_updates_on_start": True,
    "bg_animation": True,
    "bg_anim_type": "particles_waves",
    "circle_size": "medium",
    "view_mode": "circles",
    "sounds_enabled": True,
    "sound_volume": 70,
    "snow_enabled": False,
    "garland_enabled": False,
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