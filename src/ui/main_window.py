import threading

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QMenu,
    QSystemTrayIcon,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from core.config import load_config
from core.icon_utils import ensure_app_icon
from core.theme import THEMES, build_stylesheet
from core.updater import check_for_update
from core.version import GITHUB_REPO
from ui.add_tab import AddTab
from ui.festive import GarlandWidget, SnowOverlay
from ui.home_tab import HomeTab
from ui.settings_tab import SettingsTab
from ui.toast import Toast
from ui.update_dialog import UpdateDialog


class MainWindow(QMainWindow):
    update_checked = Signal(object, bool)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("OpenApps")
        self.resize(720, 580)
        self.setMinimumSize(540, 460)
        self._force_quit = False
        self._tray_hint_shown = False

        self.app_icon = ensure_app_icon()
        self.setWindowIcon(self.app_icon)

        self.config = load_config()

        self.central = QWidget(self)
        self.central.setObjectName("Central")
        central_layout = QVBoxLayout(self.central)
        central_layout.setContentsMargins(10, 6, 10, 10)
        central_layout.setSpacing(6)

        self.garland = GarlandWidget(self.central)
        self.garland.hide()
        central_layout.addWidget(self.garland)

        self.tabs = QTabWidget()
        self.home_tab = HomeTab(self.config)
        self.add_tab = AddTab(self.config)
        self.settings_tab = SettingsTab(self.config)

        self.tabs.addTab(self.home_tab, "Главная")
        self.tabs.addTab(self.add_tab, "Добавить")
        self.tabs.addTab(self.settings_tab, "Настройки")
        central_layout.addWidget(self.tabs, 1)

        self.setCentralWidget(self.central)

        self.snow = SnowOverlay(self)
        self.snow.setGeometry(self.rect())
        self.snow.hide()

        self.toast = Toast(self)

        self.home_tab.notify.connect(self.show_toast)
        self.add_tab.notify.connect(self.show_toast)
        self.settings_tab.notify.connect(self.show_toast)
        self.add_tab.apps_changed.connect(self.home_tab.reload_apps)
        self.settings_tab.theme_changed.connect(self.apply_theme)
        self.settings_tab.monitor_changed.connect(self.home_tab.update_monitor_visibility)
        self.settings_tab.check_updates_requested.connect(
            lambda: self.check_updates(silent=False)
        )

        self.update_checked.connect(self._on_update_checked)

        self.home_tab.update_monitor_visibility(self.config.get("show_monitor", True))

        self._setup_tray()
        self.apply_theme(self.config.get("theme", "dark"))

        if self.config.get("check_updates_on_start", True):
            QTimer.singleShot(2500, lambda: self.check_updates(silent=True))

    def _setup_tray(self):
        self.tray = QSystemTrayIcon(self.app_icon, self)
        self.tray.setToolTip("OpenApps")

        menu = QMenu(self)
        open_action = menu.addAction("Открыть")
        open_action.triggered.connect(self.show_and_raise)

        hide_action = menu.addAction("Свернуть в трей")
        hide_action.triggered.connect(self.hide)

        menu.addSeparator()
        exit_action = menu.addAction("Выход")
        exit_action.triggered.connect(self._quit_app)

        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

    def _on_tray_activated(self, reason):
        if reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick):
            self.show_and_raise()

    def show_and_raise(self):
        self.showNormal()
        self.activateWindow()
        self.raise_()

    def _quit_app(self):
        self._force_quit = True
        self.tray.hide()
        QApplication.instance().quit()

    def closeEvent(self, event):
        if not self._force_quit and self.tray.isVisible():
            event.ignore()
            self.hide()
            if not self._tray_hint_shown:
                self._tray_hint_shown = True
                self.tray.showMessage(
                    "OpenApps",
                    "Приложение свёрнуто в трей. Двойной клик — открыть.",
                    QSystemTrayIcon.Information,
                    2200,
                )
            return
        super().closeEvent(event)

    def apply_theme(self, theme_key: str):
        QApplication.instance().setStyleSheet(build_stylesheet(theme_key))
        if hasattr(self, "home_tab"):
            self.home_tab.apply_theme(theme_key)

        festive = bool(THEMES.get(theme_key, THEMES["dark"]).get("festive"))
        self.garland.setVisible(festive)
        self.snow.setVisible(festive)
        if festive:
            self.snow.setGeometry(self.rect())
            self.snow.raise_()
            if self.toast.isVisible():
                self.toast.raise_()

    def show_toast(self, text: str):
        if self.config.get("notifications", True):
            self.toast.show_message(text)

    def check_updates(self, silent: bool = False):
        if not GITHUB_REPO or "/" not in GITHUB_REPO or "ТВОЙ_НИК" in GITHUB_REPO:
            if not silent:
                self.show_toast("Укажи GITHUB_REPO в version.py")
            return

        def worker():
            info = check_for_update()
            self.update_checked.emit(info, silent)

        threading.Thread(target=worker, daemon=True).start()

    def _on_update_checked(self, info, silent):
        if info:
            dlg = UpdateDialog(info, self)
            dlg.install_finished.connect(self._quit_app)
            dlg.exec()
        elif not silent:
            self.show_toast("Обновлений нет")

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.snow.setGeometry(self.rect())
        if self.toast.isVisible():
            self.toast._reposition()