import ctypes
import threading
import time

try:
    from ctypes import wintypes
except Exception:
    wintypes = None

from PySide6.QtCore import QEvent, QPoint, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from core.config import load_config, save_config
from core.hotkeys import HotkeyManager
from core.icon_utils import ensure_app_icon
from core.logger import log_event
from core.processes import close_app, get_running_map, get_system_stats, launch_app
from core.sound import play_ui_sound
from core.theme import build_stylesheet_from_dict, get_theme
from core.updater import check_for_update, get_latest_release, is_newer
from core.version import GITHUB_REPO, __version__
from ui.add_tab import AddTab
from ui.bg_animation import BackgroundAnimation
from ui.festive import GarlandWidget, SnowOverlay
from ui.home_tab import HomeTab
from ui.nav_button import NavButton
from ui.scenarios_tab import ScenariosTab
from ui.settings_tab import SettingsTab
from ui.sidebar_monitor import SidebarMonitor
from ui.title_bar import TitleBar
from ui.toast import Toast
from ui.update_dialog import UpdateDialog

DISCORD_URL = "https://discord.gg/CGJx5MYj6w"


class DiscordButton(QPushButton):
    def __init__(self, url: str, parent=None):
        super().__init__(parent)
        self.url = url
        self._theme = {"accent": "#5865F2", "card": "#1c2030", "card_hover": "#262c44", "border": "#30354a"}
        self._hovered = False
        self.setFixedSize(46, 38)
        self.setFlat(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("Наш Discord-сервер")
        self.setStyleSheet("QPushButton { background: transparent; border: none; padding: 0px; }")
        self.clicked.connect(self._open)

    def set_theme(self, theme: dict):
        self._theme = theme
        self.update()

    def _open(self):
        QDesktopServices.openUrl(QUrl(self.url))

    def enterEvent(self, event):
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        bg = QColor("#5865F2" if self._hovered else self._theme.get("card", "#1c2030"))
        border = QColor("#8a95ff" if self._hovered else self._theme.get("border", "#30354a"))
        p.setPen(QPen(border, 1.4))
        p.setBrush(bg)
        p.drawRoundedRect(self.rect().adjusted(2, 2, -2, -2), 10, 10)

        cx = self.width() / 2.0
        cy = self.height() / 2.0
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#ffffff"))

        body = QPainterPath()
        body.addRoundedRect(cx - 11, cy - 8, 22, 15, 7.5, 7.5)
        p.drawPath(body)

        ear_l = QPainterPath()
        ear_l.moveTo(cx - 7, cy - 7)
        ear_l.lineTo(cx - 10, cy - 11)
        ear_l.lineTo(cx - 4, cy - 9)
        ear_l.closeSubpath()
        p.drawPath(ear_l)

        ear_r = QPainterPath()
        ear_r.moveTo(cx + 7, cy - 7)
        ear_r.lineTo(cx + 10, cy - 11)
        ear_r.lineTo(cx + 4, cy - 9)
        ear_r.closeSubpath()
        p.drawPath(ear_r)

        p.setBrush(bg)
        p.drawEllipse(QPoint(int(cx - 5), int(cy + 1)), 2, 2)
        p.drawEllipse(QPoint(int(cx + 5), int(cy + 1)), 2, 2)
        p.end()


class MainWindow(QMainWindow):
    update_checked = Signal(object, bool)
    whats_new_fetched = Signal(object)
    hotkey_pressed = Signal(str)

    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.Window | Qt.FramelessWindowHint)
        self.setWindowTitle("OpenApps")
        self.resize(980, 680)
        self.setMinimumSize(780, 540)
        self._force_quit = False
        self._tray_hint_shown = False

        self.app_icon = ensure_app_icon()
        self.setWindowIcon(self.app_icon)

        self.config = load_config()

        self.central = QWidget(self)
        self.central.setObjectName("Central")

        self.bg_anim = BackgroundAnimation(self.central)
        self.bg_anim.set_mode(self.config.get("bg_anim_type", "particles_waves"))
        self.bg_anim.set_animation_enabled(self.config.get("bg_animation", True))
        self.bg_anim.setGeometry(self.central.rect())

        central_layout = QVBoxLayout(self.central)
        central_layout.setContentsMargins(0, 0, 0, 0)
        central_layout.setSpacing(0)

        self.title_bar = TitleBar(self.central)
        central_layout.addWidget(self.title_bar)

        self.garland = GarlandWidget(self.central)
        self.garland.setVisible(bool(self.config.get("garland_enabled", False)))
        central_layout.addWidget(self.garland)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)
        central_layout.addLayout(body, 1)

        self.sidebar = QFrame()
        self.sidebar.setObjectName("Sidebar")
        self.sidebar.setFixedWidth(156)
        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setContentsMargins(10, 14, 10, 14)
        sidebar_layout.setSpacing(6)

        header_row = QHBoxLayout()
        header_row.setSpacing(6)

        title = QLabel("OpenApps")
        title.setObjectName("SidebarTitle")
        header_row.addWidget(title)
        header_row.addStretch()

        badge = QLabel(f"v{__version__}")
        badge.setObjectName("SidebarBadge")
        header_row.addWidget(badge)
        sidebar_layout.addLayout(header_row)

        divider = QFrame()
        divider.setFixedHeight(1)
        divider.setStyleSheet("background-color: rgba(255,255,255,0.08); border: none;")
        sidebar_layout.addWidget(divider)
        sidebar_layout.addSpacing(4)

        self.btn_home = NavButton("home", "Главная")
        self.btn_add = NavButton("add", "Добавить")
        self.btn_scenarios = NavButton("scenario", "Сценарии")
        self.btn_settings = NavButton("settings", "Настройки")

        sidebar_layout.addWidget(self.btn_home)
        sidebar_layout.addWidget(self.btn_add)
        sidebar_layout.addWidget(self.btn_scenarios)
        sidebar_layout.addWidget(self.btn_settings)
        sidebar_layout.addStretch()

        discord_col = QVBoxLayout()
        discord_col.setSpacing(2)
        discord_col.setAlignment(Qt.AlignHCenter)

        self.discord_label = QLabel("Заходи к нам")
        self.discord_label.setAlignment(Qt.AlignCenter)
        self.discord_label.setStyleSheet("font-size: 11px; font-weight: 700;")
        discord_col.addWidget(self.discord_label)

        self.discord_arrow = QLabel("▼")
        self.discord_arrow.setAlignment(Qt.AlignCenter)
        self.discord_arrow.setStyleSheet("font-size: 9px;")
        discord_col.addWidget(self.discord_arrow)

        self.discord_btn = DiscordButton(DISCORD_URL)
        discord_col.addWidget(self.discord_btn, alignment=Qt.AlignHCenter)

        sidebar_layout.addLayout(discord_col)
        sidebar_layout.addSpacing(4)

        self.sidebar_monitor = SidebarMonitor(self.sidebar)
        self.sidebar_monitor.setVisible(self.config.get("show_monitor", True))
        sidebar_layout.addWidget(self.sidebar_monitor)
        sidebar_layout.addSpacing(4)

        stat_card = QFrame()
        stat_card.setObjectName("SidebarStat")
        stat_layout = QVBoxLayout(stat_card)
        stat_layout.setContentsMargins(10, 8, 10, 8)
        stat_layout.setSpacing(3)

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
        self.scenarios_tab = ScenariosTab(self.config)
        self.settings_tab = SettingsTab(self.config)

        self.stack.addWidget(self.home_tab)
        self.stack.addWidget(self.add_tab)
        self.stack.addWidget(self.scenarios_tab)
        self.stack.addWidget(self.settings_tab)
        body.addWidget(self.stack, 1)

        self.setCentralWidget(self.central)
        self.bg_anim.lower()

        self.snow = SnowOverlay(self)
        self.snow.setGeometry(self.rect())
        self.snow.setVisible(bool(self.config.get("snow_enabled", False)))

        self.toast = Toast(self)

        self.btn_home.clicked.connect(lambda: self._switch_page(0))
        self.btn_add.clicked.connect(lambda: self._switch_page(1))
        self.btn_scenarios.clicked.connect(lambda: self._switch_page(2))
        self.btn_settings.clicked.connect(lambda: self._switch_page(3))

        self.home_tab.notify.connect(self.show_toast)
        self.add_tab.notify.connect(self.show_toast)
        self.scenarios_tab.notify.connect(self.show_toast)
        self.settings_tab.notify.connect(self.show_toast)

        self.add_tab.apps_changed.connect(self._on_apps_changed)
        self.scenarios_tab.scenarios_changed.connect(self._on_scenarios_changed)
        self.home_tab.scenario_run.connect(self._run_scenario)
        self.scenarios_tab.run_scenario_requested.connect(self._run_scenario)

        self.settings_tab.theme_changed.connect(self.apply_theme)
        self.settings_tab.circle_size_changed.connect(self._on_circle_size_changed)
        self.settings_tab.view_mode_changed.connect(self._on_view_mode_changed)
        self.settings_tab.monitor_changed.connect(self._on_monitor_changed)
        self.settings_tab.bg_animation_changed.connect(self._on_bg_animation_changed)
        self.settings_tab.bg_anim_type_changed.connect(self._on_bg_anim_type_changed)
        self.settings_tab.snow_changed.connect(self._on_snow_changed)
        self.settings_tab.garland_changed.connect(self._on_garland_changed)
        self.settings_tab.check_updates_requested.connect(
            lambda: self.check_updates(silent=False)
        )
        self.settings_tab.whats_new_requested.connect(self.show_whats_new)

        self.home_tab.edit_requested.connect(self._on_edit_requested)

        self.update_checked.connect(self._on_update_checked)
        self.whats_new_fetched.connect(self._on_whats_new_fetched)
        self.hotkey_pressed.connect(self._on_hotkey)

        self.hotkeys = HotkeyManager(self)
        self.hotkeys.attach(self)
        self.hotkeys.triggered.connect(self.hotkey_pressed.emit)

        self._switch_page(0)
        self._setup_tray()
        self.apply_theme(self.config.get("theme", "dark"))
        self._register_hotkeys()

        self.side_timer = QTimer(self)
        self.side_timer.timeout.connect(self._update_sidebar_stats)
        self.side_timer.start(1000)
        self._update_sidebar_stats()

        if self.config.get("check_updates_on_start", True):
            QTimer.singleShot(2500, lambda: self.check_updates(silent=True))

        log_event("OpenApps запущен")

    def _play_click(self, kind: str = "click"):
        play_ui_sound(
            kind,
            self.config.get("sounds_enabled", True),
            int(self.config.get("sound_volume", 70)),
        )

    def _on_bg_anim_type_changed(self, mode: str):
        self.config["bg_anim_type"] = mode
        save_config(self.config)
        self.bg_anim.set_mode(mode)

    def _on_snow_changed(self, enabled: bool):
        self.config["snow_enabled"] = enabled
        save_config(self.config)
        self.snow.setGeometry(self.rect())
        self.snow.setVisible(enabled)
        if enabled:
            self.snow.raise_()

    def _on_garland_changed(self, enabled: bool):
        self.config["garland_enabled"] = enabled
        save_config(self.config)
        self.garland.setVisible(enabled)

    def nativeEvent(self, eventType, message):
        if wintypes is not None and eventType == b"windows_generic_MSG":
            try:
                msg = wintypes.MSG.from_address(int(message))
                if msg.message == 0x0084:
                    if not self.isMaximized():
                        x = ctypes.c_short(msg.lParam & 0xFFFF).value
                        y = ctypes.c_short((msg.lParam >> 16) & 0xFFFF).value
                        local = self.mapFromGlobal(QPoint(x, y))
                        w, h = self.width(), self.height()
                        border = 6

                        on_left = local.x() < border
                        on_right = local.x() >= w - border
                        on_top = local.y() < border
                        on_bottom = local.y() >= h - border

                        if on_top and on_left:
                            return True, 13
                        if on_top and on_right:
                            return True, 14
                        if on_bottom and on_left:
                            return True, 16
                        if on_bottom and on_right:
                            return True, 17
                        if on_left:
                            return True, 10
                        if on_right:
                            return True, 11
                        if on_top:
                            return True, 12
                        if on_bottom:
                            return True, 15
            except Exception:
                pass
        return super().nativeEvent(eventType, message)

    def changeEvent(self, event):
        if event.type() == QEvent.Type.WindowStateChange:
            self.title_bar.set_maximized(self.isMaximized())
            if hasattr(self, "bg_anim"):
                self.bg_anim.setGeometry(self.central.rect())
            self.snow.setGeometry(self.rect())
        super().changeEvent(event)

    def _register_hotkeys(self):
        bindings = {}
        for a in self.config.get("apps", []):
            hk = (a.get("hotkey") or "").strip()
            if hk:
                bindings[hk] = a["id"]
        self.hotkeys.register_all(bindings)

    def _on_hotkey(self, app_id: str):
        log_event(f"Горячая клавиша: {app_id}")
        self.show_and_raise()
        self.home_tab.trigger_app_by_id(app_id)

    def _on_apps_changed(self):
        self.home_tab.reload_apps()
        self.scenarios_tab.reload_all()
        self._register_hotkeys()
        self._update_sidebar_stats()

    def _on_scenarios_changed(self):
        self.home_tab.reload_scenarios()

    def _run_scenario(self, scenario_id: str):
        sc = next((s for s in self.config.get("scenarios", []) if s["id"] == scenario_id), None)
        if not sc:
            return
        apps_by_id = {a["id"]: a for a in self.config.get("apps", [])}
        items = sc.get("items", [])
        sc_name = sc.get("name", "Сценарий")
        self.show_toast(f"Запуск сценария «{sc_name}»...")
        self._play_click("toggle_on")

        def worker():
            rmap = get_running_map(force=True)
            started = 0
            closed = 0
            for it in items:
                app = apps_by_id.get(it.get("app_id"))
                if not app:
                    continue
                proc = (app.get("process") or "").strip().lower()
                state = it.get("state")
                if state == "on":
                    if proc and proc in rmap:
                        continue
                    try:
                        launch_app(app)
                        started += 1
                        time.sleep(0.3)
                    except Exception as e:
                        log_event(f"Сценарий «{sc_name}»: ошибка запуска {app.get('name')}: {e}")
                elif state == "off":
                    if not proc or proc not in rmap:
                        continue
                    try:
                        close_app(app)
                        closed += 1
                        time.sleep(0.2)
                    except Exception as e:
                        log_event(f"Сценарий «{sc_name}»: ошибка остановки {app.get('name')}: {e}")
            log_event(f"Сценарий «{sc_name}» выполнен: запущено {started}, остановлено {closed}")
            self.show_toast(f"Сценарий «{sc_name}»: запущено {started}, остановлено {closed}")
            QTimer.singleShot(0, self.home_tab._tick)

        threading.Thread(target=worker, daemon=True).start()

    def _on_circle_size_changed(self, size_key: str):
        self.config["circle_size"] = size_key
        self.home_tab.set_circle_size(size_key)

    def _on_view_mode_changed(self, mode: str):
        self.config["view_mode"] = mode
        self.home_tab.set_view_mode(mode)

    def _on_monitor_changed(self, visible: bool):
        self.sidebar_monitor.setVisible(visible)

    def _on_edit_requested(self, app_id: str):
        self._switch_page(1)
        self.add_tab.edit_app_by_id(app_id)
        self.add_tab.name_input.setFocus()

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

        stats = get_system_stats()
        self.sidebar_monitor.set_stats(
            stats["cpu"],
            stats["ram_percent"],
            stats["ram_used_gb"],
            stats["ram_total_gb"],
        )

    def _switch_page(self, index: int):
        self._play_click("click")
        self.stack.setCurrentIndex(index)
        self.btn_home.set_active(index == 0)
        self.btn_add.set_active(index == 1)
        self.btn_scenarios.set_active(index == 2)
        self.btn_settings.set_active(index == 3)

    def _on_bg_animation_changed(self, enabled: bool):
        self.config["bg_animation"] = enabled
        save_config(self.config)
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
        if self.isMaximized():
            self.showNormal()
        self.show()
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
        theme = get_theme(theme_key, self.config)
        QApplication.instance().setStyleSheet(build_stylesheet_from_dict(theme))

        if hasattr(self, "title_bar"):
            self.title_bar.set_theme(theme)
        if hasattr(self, "home_tab"):
            self.home_tab.apply_theme_dict(theme)
        if hasattr(self, "btn_home"):
            self.btn_home.set_theme_dict(theme)
            self.btn_add.set_theme_dict(theme)
            self.btn_scenarios.set_theme_dict(theme)
            self.btn_settings.set_theme_dict(theme)
        if hasattr(self, "discord_label"):
            muted = theme.get("muted", "#8a96a0")
            accent = theme.get("accent", "#c6ff00")
            self.discord_label.setStyleSheet(
                f"font-size: 11px; font-weight: 700; color: {muted}; background: transparent;"
            )
            self.discord_arrow.setStyleSheet(
                f"font-size: 9px; color: {accent}; background: transparent;"
            )
            self.discord_btn.set_theme(theme)
        if hasattr(self, "sidebar_monitor"):
            self.sidebar_monitor.set_theme(theme)
        if hasattr(self, "bg_anim"):
            self.bg_anim.set_theme(
                theme.get("anim_colors", ["#c6ff00", "#ffd84d"]),
                theme.get("dark_base", True),
            )

        festive = bool(self.config.get("garland_enabled", False))
        snow_on = bool(self.config.get("snow_enabled", False))
        self.garland.setVisible(festive)
        self.snow.setVisible(snow_on)
        if snow_on:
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
            log_event(f"Найдено обновление {info.get('version')}")
            dlg = UpdateDialog(info, self)
            dlg.install_finished.connect(self._quit_app)
            dlg.exec()
        elif not silent:
            self.show_toast("Обновлений нет")

    def show_whats_new(self):
        def worker():
            latest = get_latest_release()
            self.whats_new_fetched.emit(latest)

        threading.Thread(target=worker, daemon=True).start()

    def _on_whats_new_fetched(self, latest):
        if not latest:
            self.show_toast("Не удалось получить список изменений")
            return

        if is_newer(latest["version"], __version__) and latest.get("url"):
            dlg = UpdateDialog(latest, self)
            dlg.install_finished.connect(self._quit_app)
            dlg.exec()
            return

        notes = latest.get("notes") or "Описание изменений отсутствует."
        box = QMessageBox(self)
        box.setWindowTitle(f"Что нового в {latest['version']}")
        box.setText(notes)
        box.exec()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "bg_anim"):
            self.bg_anim.setGeometry(self.central.rect())
            self.bg_anim.lower()
        if hasattr(self, "snow"):
            self.snow.setGeometry(self.rect())
        if self.toast.isVisible():
            self.toast._reposition()