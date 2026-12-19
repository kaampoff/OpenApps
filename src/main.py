import ctypes
import subprocess
import sys

import psutil
from PySide6.QtWidgets import QApplication

from core.config import APP_DIR
from core.icon_utils import ensure_app_icon
from core.single_instance import SingleInstance
from ui.main_window import MainWindow


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def relaunch_as_admin():
    if getattr(sys, "frozen", False):
        exe = sys.executable
        params = subprocess.list2cmdline(sys.argv[1:])
    else:
        exe = sys.executable
        params = subprocess.list2cmdline(sys.argv)

    ret = ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, params, None, 1)
    if ret > 32:
        sys.exit(0)


def main():
    APP_DIR.mkdir(parents=True, exist_ok=True)
    psutil.cpu_percent(interval=None)

    if not is_admin() and "--no-elevate" not in sys.argv:
        relaunch_as_admin()

    app = QApplication(sys.argv)
    app.setApplicationName("OpenApps")
    app.setWindowIcon(ensure_app_icon())
    app.setQuitOnLastWindowClosed(False)

    single = SingleInstance()
    if single.notify_existing():
        sys.exit(0)

    single.listen()

    window = MainWindow()
    single.show_requested.connect(window.show_and_raise)

    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()