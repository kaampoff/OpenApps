import threading
import time

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QGraphicsDropShadowEffect,
    QGridLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from core.icon_utils import get_file_icon
from core.processes import (
    close_app,
    format_uptime,
    get_running_map,
    get_system_stats,
    launch_app,
)
from core.theme import THEMES


class AppItem(QPushButton):
    toggled = Signal(str)

    def __init__(self, app: dict, parent=None):
        super().__init__(parent)
        self.app = app
        self._busy = False
        self._running = False
        self._start_time = None
        self._theme_key = "dark"

        self.setObjectName("CircleBtn")
        self.setFixedSize(136, 136)
        self.setCursor(Qt.PointingHandCursor)
        self.setProperty("state", "off")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(2)
        layout.setAlignment(Qt.AlignCenter)

        self.icon_label = QLabel()
        self.icon_label.setAlignment(Qt.AlignCenter)
        self.icon_label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        icon = get_file_icon(app.get("path", ""), 22)
        self.icon_label.setPixmap(icon.pixmap(22, 22))
        layout.addWidget(self.icon_label)

        self.name_label = QLabel(app["name"])
        self.name_label.setAlignment(Qt.AlignCenter)
        self.name_label.setWordWrap(True)
        self.name_label.setMaximumWidth(108)
        self.name_label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        layout.addWidget(self.name_label)

        self.time_label = QLabel("00:00:00")
        self.time_label.setAlignment(Qt.AlignCenter)
        self.time_label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        layout.addWidget(self.time_label)

        self.status_label = QLabel("ВЫКЛ")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        layout.addWidget(self.status_label)

        self._glow = QGraphicsDropShadowEffect(self)
        self._glow.setOffset(0, 0)
        self._glow.setBlurRadius(24)
        self._glow.setColor(QColor("#ffffff"))
        self._glow.setEnabled(False)
        self.setGraphicsEffect(self._glow)

        self.clicked.connect(self._on_click)
        self._update_label_colors()

    def _on_click(self):
        if self._busy:
            return
        self.toggled.emit(self.app["id"])

    def set_busy(self, busy: bool):
        self._busy = busy
        self.setEnabled(not busy)
        if busy:
            self._apply_state("busy", "…")
        else:
            self._refresh_state_ui()

    def refresh_state(self, running_map: dict):
        proc_name = (self.app.get("process") or "").strip().lower()
        start_time = running_map.get(proc_name) if proc_name else None
        self._running = start_time is not None
        self._start_time = start_time

        if not self._busy:
            self._refresh_state_ui()

        if self._running and self._start_time:
            self.time_label.setText(format_uptime(time.time() - self._start_time))
        else:
            self.time_label.setText("00:00:00")

    def _refresh_state_ui(self):
        if self._running:
            self._apply_state("on", "ВКЛ")
        else:
            self._apply_state("off", "ВЫКЛ")

    def _apply_state(self, state: str, status_text: str):
        self.status_label.setText(status_text)
        self.setProperty("state", state)
        self._glow.setEnabled(state == "on")
        self.style().unpolish(self)
        self.style().polish(self)
        self._update_label_colors()
        self.update()

    def _update_label_colors(self):
        t = THEMES.get(self._theme_key, THEMES["dark"])
        if self._running and not self._busy:
            main_col = t["btn_on_text"]
            sub_col = t["btn_on_text"]
        else:
            main_col = t["text"]
            sub_col = t["muted"]

        self.name_label.setStyleSheet(
            f"font-size: 12px; font-weight: 700; color: {main_col}; background: transparent;"
        )
        self.time_label.setStyleSheet(
            f"font-size: 11px; color: {sub_col}; background: transparent;"
        )
        self.status_label.setStyleSheet(
            f"font-size: 10px; font-weight: 700; letter-spacing: 1px; color: {sub_col}; background: transparent;"
        )

    def apply_theme_colors(self, theme_key: str):
        self._theme_key = theme_key
        t = THEMES.get(theme_key, THEMES["dark"])
        self._glow.setColor(QColor(t["glow"]))
        self._update_label_colors()


class HomeTab(QWidget):
    notify = Signal(str)
    apps_changed = Signal()

    def __init__(self, config: dict, parent=None):
        super().__init__(parent)
        self.config = config
        self.items: dict[str, AppItem] = {}
        self._start_time = time.time()
        self._cols = 4

        self.setObjectName("Page")
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 12)
        root.setSpacing(12)

        self.empty_label = QLabel(
            "Пока нет приложений.\nПерейдите во вкладку «Добавить», чтобы создать первую кнопку."
        )
        self.empty_label.setAlignment(Qt.AlignCenter)
        self.empty_label.setObjectName("Muted")
        self.empty_label.setStyleSheet("font-size: 15px; padding: 40px;")
        root.addWidget(self.empty_label)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll_content = QWidget()
        self.grid = QGridLayout(self.scroll_content)
        self.grid.setContentsMargins(12, 12, 12, 12)
        self.grid.setSpacing(22)
        self.grid.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.scroll.setWidget(self.scroll_content)
        root.addWidget(self.scroll, 1)

        self.monitor_label = QLabel()
        self.monitor_label.setObjectName("Muted")
        self.monitor_label.setAlignment(Qt.AlignRight)
        root.addWidget(self.monitor_label)

        self.reload_apps()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(1000)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        width = self.scroll.viewport().width()
        cols = max(1, width // 170)
        if cols != self._cols:
            self._cols = cols
            self._relayout()

    def _relayout(self):
        widgets = []
        while self.grid.count():
            item = self.grid.takeAt(0)
            w = item.widget()
            if w and isinstance(w, AppItem):
                widgets.append(w)

        for i, w in enumerate(widgets):
            self.grid.addWidget(
                w, i // self._cols, i % self._cols,
                alignment=Qt.AlignTop | Qt.AlignHCenter,
            )

    def reload_apps(self):
        while self.grid.count():
            item = self.grid.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        self.items.clear()
        apps = self.config.get("apps", [])

        self.empty_label.setVisible(len(apps) == 0)
        self.scroll.setVisible(len(apps) > 0)

        theme_key = self.config.get("theme", "dark")
        for i, app in enumerate(apps):
            item = AppItem(app)
            item.apply_theme_colors(theme_key)
            item.toggled.connect(self._toggle_app)
            self.grid.addWidget(
                item, i // self._cols, i % self._cols,
                alignment=Qt.AlignTop | Qt.AlignHCenter,
            )
            self.items[app["id"]] = item

        self._tick()

    def apply_theme(self, theme_key: str):
        for item in self.items.values():
            item.apply_theme_colors(theme_key)

    def update_monitor_visibility(self, visible: bool):
        self.monitor_label.setVisible(visible)

    def _tick(self):
        running_map = get_running_map()
        for item in self.items.values():
            item.refresh_state(running_map)

        stats = get_system_stats()
        app_uptime = time.time() - self._start_time
        self.monitor_label.setText(
            f"CPU: {stats['cpu']:.0f}%  |  "
            f"RAM: {stats['ram_used_gb']:.1f}/{stats['ram_total_gb']:.1f} ГБ ({stats['ram_percent']:.0f}%)  |  "
            f"ПК: {format_uptime(stats['pc_uptime'])}  |  "
            f"Панель: {format_uptime(app_uptime)}"
        )

    def _toggle_app(self, app_id: str):
        app = next((a for a in self.config.get("apps", []) if a["id"] == app_id), None)
        item = self.items.get(app_id)
        if not app or not item:
            return

        item.set_busy(True)

        def worker():
            running_map = get_running_map()
            proc = (app.get("process") or "").strip().lower()
            was_running = bool(proc and proc in running_map)

            try:
                if was_running:
                    close_app(app)
                    msg = f"{app['name']} остановлен"
                else:
                    launch_app(app)
                    msg = f"{app['name']} открыт (от админа)"

                if proc:
                    deadline = time.time() + 2.5
                    while time.time() < deadline:
                        rmap = get_running_map()
                        now_running = proc in rmap
                        if now_running != was_running:
                            break
                        time.sleep(0.15)
            except Exception as e:
                msg = f"Ошибка ({app['name']}): {e}"

            item.set_busy(False)
            self.notify.emit(msg)
            QTimer.singleShot(0, self._tick)

        threading.Thread(target=worker, daemon=True).start()