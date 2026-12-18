import os
import subprocess
import time
from pathlib import Path

import psutil
import win32con
import win32gui
import win32process


def clean_path(raw: str) -> str:
    if not raw:
        return ""
    return raw.strip().strip('"').strip("'").strip()


def get_running_map() -> dict[str, float]:
    result = {}
    for p in psutil.process_iter(["name", "create_time"]):
        try:
            name = (p.info.get("name") or "").lower()
            if not name:
                continue
            ct = p.info.get("create_time") or time.time()
            if name not in result or ct < result[name]:
                result[name] = ct
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return result


def launch_app(app: dict):
    raw_path = clean_path(app.get("path", ""))
    if not raw_path:
        raise ValueError("Путь не указан")

    path = Path(raw_path)
    if not path.exists():
        raise FileNotFoundError(f"Файл не найден: {path}")

    suffix = path.suffix.lower()
    cwd = str(path.parent)

    if suffix in (".bat", ".cmd"):
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        subprocess.Popen(
            ["cmd.exe", "/c", str(path)],
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            startupinfo=si,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    elif suffix == ".lnk":
        os.startfile(str(path))
    else:
        subprocess.Popen([str(path)], cwd=cwd)


def _soft_close_pid(pid: int) -> bool:
    closed = False

    def enum_cb(hwnd, _):
        nonlocal closed
        try:
            _, win_pid = win32process.GetWindowThreadProcessId(hwnd)
            if win_pid == pid and win32gui.IsWindowVisible(hwnd):
                win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
                closed = True
        except Exception:
            pass
        return True

    try:
        win32gui.EnumWindows(enum_cb, None)
    except Exception:
        pass
    return closed


def close_app(app: dict, timeout: float = 3.0):
    proc_name = (app.get("process") or "").strip().lower()
    if not proc_name:
        raise ValueError("Не указано имя процесса")

    procs = []
    for p in psutil.process_iter(["pid", "name"]):
        try:
            if (p.info.get("name") or "").lower() == proc_name:
                procs.append(p)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    if not procs:
        return

    children = []
    for p in procs:
        try:
            children.extend(p.children(recursive=True))
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    any_soft = False
    for p in procs:
        if _soft_close_pid(p.pid):
            any_soft = True

    if any_soft:
        deadline = time.time() + timeout
        while time.time() < deadline:
            alive = False
            for p in procs + children:
                try:
                    if p.is_running() and p.status() != psutil.STATUS_ZOMBIE:
                        alive = True
                        break
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            if not alive:
                return
            time.sleep(0.15)

    for p in children + procs:
        try:
            if p.is_running():
                p.terminate()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    time.sleep(0.4)

    for p in children + procs:
        try:
            if p.is_running():
                p.kill()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass


def format_uptime(seconds: float) -> str:
    if not seconds or seconds < 0:
        return "00:00:00"
    s = int(seconds)
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    if h >= 24:
        d, h = divmod(h, 24)
        return f"{d}д {h:02d}:{m:02d}:{sec:02d}"
    return f"{h:02d}:{m:02d}:{sec:02d}"


def get_system_stats() -> dict:
    cpu = psutil.cpu_percent(interval=None)
    mem = psutil.virtual_memory()
    boot = psutil.boot_time()
    return {
        "cpu": cpu,
        "ram_percent": mem.percent,
        "ram_used_gb": mem.used / (1024 ** 3),
        "ram_total_gb": mem.total / (1024 ** 3),
        "pc_uptime": max(0.0, time.time() - boot),
    }