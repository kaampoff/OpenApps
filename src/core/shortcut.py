import ctypes
import sys
from pathlib import Path

try:
    import pythoncom
    import win32com.client
    HAS_WIN32COM = True
except Exception:
    HAS_WIN32COM = False


def _get_desktop_dir() -> Path:
    buf = ctypes.create_unicode_buffer(260)
    res = ctypes.windll.shell32.SHGetFolderPathW(None, 0x0010, None, 0, buf)
    if res == 0 and buf.value:
        return Path(buf.value)
    return Path.home() / "Desktop"


def get_shortcut_target() -> Path | None:
    if getattr(sys, "frozen", False):
        return Path(sys.executable)

    root = Path(__file__).resolve().parents[2]
    for candidate in (
        root / "dist" / "OpenApps" / "OpenApps.exe",
        root / "dist" / "OpenApps.exe",
    ):
        if candidate.exists():
            return candidate
    return None


def desktop_shortcut_path() -> Path:
    return _get_desktop_dir() / "OpenApps.lnk"


def desktop_shortcut_exists() -> bool:
    return desktop_shortcut_path().exists()


def create_desktop_shortcut(target: Path | None = None) -> tuple[bool, str]:
    target_path = target or get_shortcut_target()
    if not target_path or not target_path.exists():
        return False, "Не найден OpenApps.exe для ярлыка"

    if not HAS_WIN32COM:
        return False, "Не установлен pywin32"

    lnk_path = desktop_shortcut_path()
    try:
        pythoncom.CoInitialize()
        shell = win32com.client.Dispatch("WScript.Shell")
        shortcut = shell.CreateShortcut(str(lnk_path))
        shortcut.Targetpath = str(target_path)
        shortcut.WorkingDirectory = str(target_path.parent)
        shortcut.IconLocation = f"{target_path},0"
        shortcut.Description = "OpenApps — панель управления приложениями"
        shortcut.Save()
        return True, str(lnk_path)
    except Exception as e:
        return False, str(e)
    finally:
        try:
            pythoncom.CoUninitialize()
        except Exception:
            pass