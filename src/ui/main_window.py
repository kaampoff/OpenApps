import threading

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMenu,
    QStackedWidget,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from core.config import load_config
from core.icon_utils import ensure_app_icon
from core.processes import get_running_map
from core.theme import THEMES, build_stylesheet
from core.updater import check_for_update
from core.version import GITHUB_REPO, __version__
from ui.add_tab import AddTab
from ui.bg_animation import BackgroundAnimation
from ui.festive import GarlandWidget, SnowOverlay
from ui.home_tab import HomeTab
from ui.nav_button import NavButton
from ui.settings_tab import SettingsTab
from ui.toast import Toast
from ui.update_dialog import UpdateDialog


class MainWindow(QMainWindow):
    update_checked = Signal(object, bool)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("OpenApps")
        self.resize(900, 620)
        self.setMinimumSize(720, 500)
        self._force_quit = False
        self._tray_hint_shown = False

        self.app_icon = ensure_app_icon()
        self.setWindowIcon(self.app_icon)

        self.config = load_config()

        self.central = QWidget(self)
        self.central.setObjectName("Central")

        self.bg_anim = BackgroundAnimation(self.central)
        self.bg_anim.set_animation_enabled(self.config.get("bg_animation", True))
        self.bg_anim.setGeometry(self.central.rect())

        central_layout = QVBoxLayout(self.central)
        central_layout.setContentsMargins(0, 0, 0, 0)
        central_layout.setSpacing(0)

        self.garland = GarlandWidget(self.central)
        self.garland.hide()
        central_layout.addWidget(self.garland)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)
        central_layout.addLayout(body, 1)

        self.sidebar = QFrame()
        self.sidebar.setObjectName("Sidebar")
        self.sidebar.setFixedWidth(150)
        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setContentsMargins(12, 18, 12, 16)
        sidebar_layout.setSpacing(10)

        header_row = QHBoxLayout()
        header_row.setSpacing(6)
        title = QLabel("OpenApps")
        title.setObjectName("SidebarTitle")
        badge = QLabel(f"v{__version__}")
        badge.setObjectName("SidebarBadge")
        header_row.addWidget(title)
        header_row.addStretch()
        header_row.addWidget(badge)
        sidebar_layout.addLayout(header_row)

        divider = QFrame()
        divider.setFixedHeight(1)
        divider.setStyleSheet("background-color: rgba(255,255,255,0.08); border: none;")
        sidebar_layout.addWidget(divider)
        sidebar_layout.addSpacing(6)

        self.btn_home = NavButton("home", "Главная")
        self.btn_add = NavButton("add", "Добавить")
        self.btn_settings = NavButton("settings", "Настройки")

        sidebar_layout.addWidget(self.btn_home)
        sidebar_layout.addWidget(self.btn_add)
        sidebar_layout.addWidget(self.btn_settings)
        sidebar_layout.addStretch()

        stat_card = QFrame()
        stat_card.setObjectName("SidebarStat")
        stat_layout = QVBoxLayout(stat_card)
        stat_layout.setContentsMargins(10, 10, 10, 10)
        stat_layout.setSpacing(4)

        self.side_active_label = QLabel("● Активно: 0")
        self.side_active_label.setStyleSheet("font-weight: 700; font-size: 12px;")
        self.side_hint_label = QLabel("Всего: 0")
        self.side_hint_label.setObjectName("Muted")
        self.side_hint_label.setStyleSheet("font-size: 11px;")
        stat_layout.addWidget(self.side_active_label)
        stat_layout.addWidget(self.side_hint_label)

        sidebar_layout.addWidget(stat_card)
        body.addWidget(self.sidebar)

        self.stack = QStackedWidget()
        self.home_tab = HomeTab(self.config)
        self.add_tab = AddTab(self.config)
        self.settings_tab = SettingsTab(self.config)

        self.stack.addWidget(self.home_tab)
        self.stack.addWidget(self.add_tab)
        self.stack.addWidget(self.settings_tab)
        body.addWidget(self.stack, 1)

        self.setCentralWidget(self.central)
        self.bg_anim.lower()

        self.snow = SnowOverlay(self)
        self.snow.setGeometry(self.rect())
        self.snow.hide()

        self.toast = Toast(self)

        self.btn_home.clicked.connect(lambda: self._switch_page(0))
        self.btn_add.clicked.connect(lambda: self._switch_page(1))
        self.btn_settings.clicked.connect(lambda: self._switch_page(2))

        self.home_tab.notify.connect(self.show_toast)
        self.add_tab.notify.connect(self.show_toast)
        self.settings_tab.notify.connect(self.show_toast)
        self.add_tab.apps_changed.connect(self._on_apps_changed)
        self.settings_tab.theme_changed.connect(self.apply_theme)
        self.settings_tab.monitor_changed.connect(self.home_tab.update_monitor_visibility)
        self.settings_tab.bg_animation_changed.connect(self._on_bg_animation_changed)
        self.settings_tab.check_updates_requested.connect(
            lambda: self.check_updates(silent=False)
        )

        self.update_checked.connect(self._on_update_checked)

        self.home_tab.update_monitor_visibility(self.config.get("show_monitor", True))

        self._switch_page(0)
        self._setup_tray()
        self.apply_theme(self.config.get("theme", "dark"))

        self.side_timer = QTimer(self)
        self.side_timer.timeout.connect(self._update_sidebar_stats)
        self.side_timer.start(1500)
        self._update_sidebar_stats()

        if self.config.get("check_updates_on_start", True):
            QTimer.singleShot(2500, lambda: self.check_updates(silent=True))

    def _on_apps_changed(self):
        self.home_tab.reload_apps()
        self._update_sidebar_stats()

    def _update_sidebar_stats(self):
        apps = self.config.get("apps", [])
        rmap = get_running_map()
        active = 0
        for a in apps:
            proc = (a.get("process") or "").strip().lower()
            if proc and proc in rmap:
                active += 1
        self.side_active_label.setText(f"● Активно: {active}")
        self.side_hint_label.setText(f"Всего: {len(apps)}")

    def _switch_page(self, index: int):
        self.stack.setCurrentIndex(index)
        self.btn_home.set_active(index == 0)
        self.btn_add.set_active(index == 1)
        self.btn_settings.set_active(index == 2)

    def _on_bg_animation_changed(self, enabled: bool):
        self.bg_anim.set_animation_enabled(enabled)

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
        theme = THEMES.get(theme_key, THEMES["dark"])
        QApplication.instance().setStyleSheet(build_stylesheet(theme_key))

        if hasattr(self, "home_tab"):
            self.home_tab.apply_theme(theme_key)
        if hasattr(self, "btn_home"):
            self.btn_home.set_theme(theme_key)
            self.btn_add.set_theme(theme_key)
            self.btn_settings.set_theme(theme_key)
        if hasattr(self, "bg_anim"):
            self.bg_anim.set_theme(
                theme.get("anim_colors", ["#c6ff00", "#ffd84d"]),
                theme.get("dark_base", True),
            )

        festive = bool(theme.get("festive"))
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
        if hasattr(self, "bg_anim"):
            self.bg_anim.setGeometry(self.central.rect())
            self.bg_anim.lower()
        self.snow.setGeometry(self.rect())
        if self.toast.isVisible():
            self.toast._reposition()