import subprocess
import sys
from pathlib import Path

TASK_NAME = "OpenApps"


def _target_command() -> str:
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    main_py = Path(__file__).resolve().parents[1] / "main.py"
    return f'"{sys.executable}" "{main_py}"'


def _run_schtasks(args: list[str]) -> tuple[bool, str]:
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    proc = subprocess.run(
        ["schtasks.exe"] + args,
        capture_output=True,
        text=True,
        encoding="cp866",
        errors="ignore",
        startupinfo=si,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    return proc.returncode == 0, (proc.stdout or proc.stderr or "").strip()


def is_autostart_enabled() -> bool:
    ok, _ = _run_schtasks(["/Query", "/TN", TASK_NAME])
    return ok


def enable_autostart() -> tuple[bool, str]:
    target = _target_command()
    return _run_schtasks([
        "/Create",
        "/F",
        "/TN", TASK_NAME,
        "/TR", target,
        "/SC", "ONLOGON",
        "/RL", "HIGHEST",
    ])


def disable_autostart() -> tuple[bool, str]:
    return _run_schtasks(["/Delete", "/TN", TASK_NAME, "/F"])