import datetime
from collections import deque
from pathlib import Path

from core.config import APP_DIR

LOG_PATH = Path(APP_DIR) / "events.log"
_MEMORY_LOG: deque[str] = deque(maxlen=200)


def log_event(text: str) -> None:
    ts = datetime.datetime.now().strftime("%d.%m.%Y %H:%M:%S")
    line = f"[{ts}] {text}"
    _MEMORY_LOG.append(line)
    try:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError:
        pass


def get_recent_events(limit: int = 20) -> list[str]:
    if _MEMORY_LOG:
        return list(_MEMORY_LOG)[-limit:]
    if not LOG_PATH.exists():
        return []
    try:
        lines = LOG_PATH.read_text(encoding="utf-8", errors="ignore").splitlines()
        return lines[-limit:]
    except OSError:
        return []


def clear_log() -> None:
    _MEMORY_LOG.clear()
    try:
        if LOG_PATH.exists():
            LOG_PATH.unlink()
    except OSError:
        pass