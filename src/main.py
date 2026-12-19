import ctypes
import os
import subprocess
import sys
import traceback
from pathlib import Path

import psutil
from PySide6.QtWidgets import QApplication, QMessageBox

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
    no_elevate_flag = "--no-elevate"

    if getattr(sys, "frozen", False):
        exe = sys.executable
        args = sys.argv[1:]
        workdir = str(Path(exe).resolve().parent)
    else:
        exe = sys.executable
        script = os.path.abspath(sys.argv[0])
        args = [script] + sys.argv[1:]
        workdir = os.getcwd()

    if no_elevate_flag not in args:
        args.append(no_elevate_flag)

    params = subprocess.list2cmdline(args)
    ret = ctypes.windll.shell32.ShellExecuteW(
        None, "runas", exe, params, workdir, 1
    )
    if ret > 32:
        sys.exit(0)


def write_crash_log(tb: str):
    try:
        APP_DIR.mkdir(parents=True, exist_ok=True)
        log_path = Path(APP_DIR) / "crash.log"
        log_path.write_text(tb, encoding="utf-8")
    except Exception:
        pass


def main():
    try:
        APP_DIR.mkdir(parents=True, exist_ok=True)
        psutil.cpu_percent(interval=None)

        if not is_admin() and "--no-elevate" not in sys.argv:
            relaunch_as_admin()

        app = QApplication(sys.argv)
        app.setStyle("Fusion")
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
    except Exception:
        tb = traceback.format_exc()
        write_crash_log(tb)
        try:
            app = QApplication.instance() or QApplication(sys.argv)
            QMessageBox.critical(
                None,
                "OpenApps — ошибка запуска",
                f"Произошла ошибка:\n\n{tb[-1800:]}\n\nПодробности: {Path(APP_DIR) / 'crash.log'}",
            )
        except Exception:
            print(tb)
        sys.exit(1)


if __name__ == "__main__":
    main()