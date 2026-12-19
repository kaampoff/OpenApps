import math
import os
import threading
import time
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QMimeData, QPoint, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor,
    QConicalGradient,
    QDrag,
    QFont,
    QFontMetrics,
    QPainter,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsOpacityEffect,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from core.config import save_config
from core.icon_utils import get_file_icon
from core.logger import log_event
from core.processes import (
    clean_path,
    close_app,
    format_uptime,
    get_process_resource,
    get_running_map,
    launch_app,
)
from core.sound import play_ui_sound
from core.theme import THEMES, get_theme, hex_to_rgb

SIZES = {
    "small": {
        "px": 104, "cell": 132, "icon": 20,
        "f_name": 11, "f_time": 9, "f_status": 8,
        "max_w": 72,
    },
    "medium": {
        "px": 136, "cell": 168, "icon": 24,
        "f_name": 12, "f_time": 10, "f_status": 9,
        "max_w": 92,
    },
    "large": {
        "px": 168, "cell": 204, "icon": 28,
        "f_name": 13, "f_time": 11, "f_status": 10,
        "max_w": 116,
    },
}

WEEKDAYS = [
    "понедельник", "вторник", "среда", "четверг",
    "пятница", "суббота", "воскресенье",
]
MONTHS = [
    "января", "февраля", "марта", "апреля", "мая", "июня",
    "июля", "августа", "сентября", "октября", "ноября", "декабря",
]


def _rel_luminance(hex_color: str) -> float:
    r, g, b = [c / 255.0 for c in hex_to_rgb(hex_color)]

    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def _best_text_colors(
    bg_hex: str,
    dark_col: str = "#12161a",
    dark_sub: str = "#4a5560",
    light_col: str = "#f5f7fa",
    light_sub: str = "#a0aab5",
) -> tuple[QColor, QColor]:
    lum = _rel_luminance(bg_hex)
    c_white = 1.05 / (lum + 0.05)
    c_dark = (lum + 0.05) / 0.056
    if c_dark >= c_white:
        return QColor(dark_col), QColor(dark_sub)
    return QColor(light_col), QColor(light_sub)


def _alpha_color(color: QColor, factor: float) -> QColor:
    c = QColor(color)
    c.setAlpha(int(max(0, min(255, c.alpha() * factor))))
    return c


def _wrap_text_to_lines(text: str, fm: QFontMetrics, max_width: int, max_lines: int = 2) -> list[str]:
    text = " ".join((text or "").split())
    if not text:
        return [""]
    if fm.horizontalAdvance(text) <= max_width:
        return [text]

    lines: list[str] = []
    i = 0
    n = len(text)
    while i < n and len(lines) < max_lines:
        lo, hi = i + 1, n
        best = i + 1
        while lo <= hi:
            mid = (lo + hi) // 2
            if fm.horizontalAdvance(text[i:mid]) <= max_width:
                best = mid
                lo = mid + 1
            else:
                hi = mid - 1
        end = best
        if len(lines) < max_lines - 1 and end < n:
            space_pos = text.rfind(" ", i, end)
            if space_pos != -1 and space_pos > i:
                end = space_pos
        lines.append(text[i:end].strip())
        i = end
        while i < n and text[i] == " ":
            i += 1

    if i < n and lines:
        last = lines[-1]
        while last and fm.horizontalAdvance(last + "…") > max_width:
            last = last[:-1]
        lines[-1] = last.rstrip() + "…"

    return lines


class AppItem(QPushButton):
    toggled = Signal(str)
    restart_requested = Signal(str)
    edit_requested = Signal(str)
    delete_requested = Signal(str)
    reorder_requested = Signal(str, str)

    def __init__(self, app: dict, size_key: str = "medium", theme: dict | None = None, parent=None):
        super().__init__(parent)
        self.app = app
        self._busy = False
        self._running = False
        self._start_time = None
        self._time_text = "00:00:00"
        self._theme = theme or THEMES["dark"]
        self._size_key = size_key
        self._press_global = QPoint()
        self._drag_started = False

        self._hover_target = 0.0
        self._hover_anim = 0.0
        self._dim_target = 0.0
        self._dim_anim = 0.0
        self._pulse = 0.0

        self.setObjectName("CircleBtn")
        self.setFlat(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setAcceptDrops(True)
        self.setStyleSheet("QPushButton { background: transparent; border: none; padding: 0px; }")

        s = SIZES.get(size_key, SIZES["medium"])
        self._px = s["px"]
        self._cell = s["cell"]

        self._font_name = QFont("Segoe UI")
        self._font_time = QFont("Segoe UI")
        self._font_status = QFont("Segoe UI")
        self._name_lines: list[str] = []

        self._icon = get_file_icon(app.get("path", ""), s["icon"])
        self._icon_size = s["icon"]
        self._icon_pm = self._icon.pixmap(s["icon"], s["icon"])

        self._click_timer = QTimer(self)
        self._click_timer.setSingleShot(True)
        self._click_timer.timeout.connect(self._emit_toggle)

        self.apply_size(size_key)
        self.setToolTip(app.get("name", ""))

    def _recalc_fonts_and_lines(self):
        s = SIZES.get(self._size_key, SIZES["medium"])

        self._font_name.setPixelSize(s["f_name"])
        self._font_name.setBold(True)

        self._font_time.setPixelSize(s["f_time"])
        self._font_time.setBold(False)

        self._font_status.setPixelSize(s["f_status"])
        self._font_status.setBold(True)

        self._icon_size = s["icon"]
        self._icon_pm = self._icon.pixmap(self._icon_size, self._icon_size)

        max_w = int(self._px * 0.68)
        fm_name = QFontMetrics(self._font_name)
        self._name_lines = _wrap_text_to_lines(self.app.get("name", ""), fm_name, max_w, 2)

    def step_animation(self) -> bool:
        active = False
        if abs(self._hover_target - self._hover_anim) > 0.005:
            self._hover_anim += (self._hover_target - self._hover_anim) * 0.25
            active = True
        else:
            self._hover_anim = self._hover_target

        if abs(self._dim_target - self._dim_anim) > 0.005:
            self._dim_anim += (self._dim_target - self._dim_anim) * 0.22
            active = True
        else:
            self._dim_anim = self._dim_target

        if (self._running and not self._busy) or self._busy:
            self._pulse = (self._pulse + 0.14) % 6.28
            active = True

        if active:
            self.update()
        return active

    def set_dimmed(self, dimmed: bool):
        self._dim_target = 1.0 if dimmed else 0.0
        self.setCursor(Qt.ArrowCursor if dimmed else Qt.PointingHandCursor)

    def _emit_toggle(self):
        if not self._busy and self._dim_target < 0.5:
            self.toggled.emit(self.app["id"])

    def apply_size(self, size_key: str):
        self._size_key = size_key
        s = SIZES.get(size_key, SIZES["medium"])
        self._px = s["px"]
        self._cell = s["cell"]

        self.setFixedSize(self._cell, self._cell)
        self._recalc_fonts_and_lines()
        self.update()

    def enterEvent(self, event):
        if self._dim_target < 0.5:
            self._hover_target = 1.0
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hover_target = 0.0
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if self._dim_target >= 0.5:
            event.accept()
            return
        if event.button() == Qt.LeftButton:
            self._press_global = event.globalPosition().toPoint()
            self._drag_started = False
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._dim_target >= 0.5:
            event.accept()
            return
        if (event.buttons() & Qt.LeftButton) and not self._busy:
            if not self._drag_started and (event.globalPosition().toPoint() - self._press_global).manhattanLength() > 12:
                self._drag_started = True
                drag = QDrag(self)
                mime = QMimeData()
                mime.setData("application/x-openapps-id", self.app["id"].encode("utf-8"))
                drag.setMimeData(mime)
                pm = self.grab()
                scaled = pm.scaled(
                    int(pm.width() * 0.85),
                    int(pm.height() * 0.85),
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation,
                )
                drag.setPixmap(scaled)
                drag.setHotSpot(QPoint(scaled.width() // 2, scaled.height() // 2))
                drag.exec(Qt.MoveAction)
                self._drag_started = False
                event.accept()
            else:
                event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self._dim_target >= 0.5:
            event.accept()
            return
        if event.button() == Qt.LeftButton:
            if self._drag_started:
                event.accept()
                return
            if self.rect().contains(event.position().toPoint()) and not self._busy:
                self._click_timer.start(180)
            event.accept()
        else:
            super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        if self._dim_target >= 0.5:
            event.accept()
            return
        if event.button() == Qt.LeftButton and not self._busy:
            self._click_timer.stop()
            self.restart_requested.emit(self.app["id"])
            event.accept()
        else:
            super().mouseDoubleClickEvent(event)

    def dragEnterEvent(self, event):
        if event.mimeData().hasFormat("application/x-openapps-id"):
            event.acceptProposedAction()

    def dropEvent(self, event):
        if event.mimeData().hasFormat("application/x-openapps-id"):
            source_id = bytes(event.mimeData().data("application/x-openapps-id")).decode("utf-8")
            if source_id != self.app["id"]:
                self.reorder_requested.emit(source_id, self.app["id"])
            event.acceptProposedAction()

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        act_restart = menu.addAction("Перезапустить")
        act_folder = menu.addAction("Открыть папку с файлом")
        menu.addSeparator()
        act_edit = menu.addAction("Редактировать")
        act_del = menu.addAction("Удалить")

        chosen = menu.exec(event.globalPos())
        if chosen == act_restart:
            self.restart_requested.emit(self.app["id"])
        elif chosen == act_folder:
            raw = clean_path(self.app.get("path", ""))
            if raw:
                folder = Path(raw).parent
                if folder.exists():
                    os.startfile(str(folder))
        elif chosen == act_edit:
            self.edit_requested.emit(self.app["id"])
        elif chosen == act_del:
            self.delete_requested.emit(self.app["id"])

    def set_busy(self, busy: bool):
        self._busy = busy
        self.setEnabled(not busy)
        self.update()

    def refresh_state(self, running_map: dict):
        proc_name = (self.app.get("process") or "").strip().lower()
        start_time = running_map.get(proc_name) if proc_name else None
        self._running = start_time is not None
        self._start_time = start_time

        if self._running and self._start_time:
            self._time_text = format_uptime(time.time() - self._start_time)
            try:
                cpu, ram = get_process_resource(proc_name)
                self.setToolTip(
                    f"{self.app['name']}\nCPU: {cpu:.1f}%  |  RAM: {ram:.0f} МБ"
                )
            except Exception:
                self.setToolTip(self.app.get("name", ""))
        else:
            self._time_text = "00:00:00"
            self.setToolTip(self.app.get("name", ""))

        return self._running

    def apply_theme_dict(self, theme: dict):
        self._theme = theme
        self.update()

    def paintEvent(self, event):
        t = self._theme
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        df = max(0.0, 1.0 - self._dim_anim * 0.68)
        if df <= 0.02:
            p.end()
            return

        p.setOpacity(df)

        w = self.width()
        h = self.height()
        cx = w / 2.0
        cy = h / 2.0
        half = min(w, h) / 2.0

        grow = self._hover_anim * 2.2
        radius = (self._px / 2.0) - 4.0 + grow
        pulse = 0.5 + 0.5 * math.sin(self._pulse)

        accent = QColor(t.get("accent", "#c6ff00"))
        glow = QColor(t.get("glow", t.get("btn_on", "#c6ff00")))

        if self._running or self._hover_anim > 0.05 or self._busy:
            glow_r = min(radius + 15 + 4 * pulse, half - 2)
            if glow_r > radius:
                base_alpha = 110 if self._running else (55 if self._hover_anim > 0.05 else 40)
                c1 = _alpha_color(glow, base_alpha / 255.0)
                c2 = QColor(glow)
                c2.setAlpha(0)
                grad = QRadialGradient(QPointF(cx, cy), glow_r)
                grad.setColorAt(radius / glow_r, c1)
                grad.setColorAt(1.0, c2)
                p.setPen(Qt.NoPen)
                p.setBrush(grad)
                p.drawEllipse(QPointF(cx, cy), glow_r, glow_r)

        if (self._running and not self._busy) or self._busy:
            orbit_r = min(radius + 3.2, half - 3)
            orbit_rect = QRectF(cx - orbit_r, cy - orbit_r, orbit_r * 2, orbit_r * 2)
            grad_c = QConicalGradient(orbit_rect.center(), -time.time() * 140.0)
            c_main = accent
            c_zero = QColor(accent)
            c_zero.setAlpha(0)
            grad_c.setColorAt(0.0, c_main)
            grad_c.setColorAt(0.28, c_zero)
            grad_c.setColorAt(0.55, c_main)
            grad_c.setColorAt(0.82, c_zero)
            grad_c.setColorAt(1.0, c_main)
            p.setPen(QPen(grad_c, 2.4))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(orbit_rect)

        if self._running:
            on_hex = t.get("btn_on", "#c6ff00")
            c_top = QColor(on_hex).lighter(112)
            c_bottom = QColor(on_hex)
            border_col = QColor(t.get("btn_on_border", on_hex))
            text_main, text_sub = _best_text_colors(
                on_hex,
                dark_col="#07140a",
                dark_sub="#1a3320",
                light_col="#ffffff",
                light_sub="#e6f0fa",
            )
        elif self._busy:
            off_hex = t.get("btn_off_hover", t.get("btn_off", "#182027"))
            c_top = QColor(off_hex).lighter(108)
            c_bottom = QColor(off_hex)
            border_col = QColor(t.get("accent", "#c6ff00"))
            text_main, text_sub = _best_text_colors(off_hex)
        else:
            off_hex = t.get("btn_off_hover") if self._hover_anim > 0.2 else t.get("btn_off", "#182027")
            c_top = QColor(off_hex).lighter(110)
            c_bottom = QColor(off_hex)
            border_col = QColor(
                t.get("muted") if self._hover_anim > 0.3 else t.get("btn_off_border", t.get("border", "#32414d"))
            )
            text_main, text_sub = _best_text_colors(off_hex)

        rect = QRectF(cx - radius, cy - radius, radius * 2, radius * 2)
        grad_bg = QRadialGradient(QPointF(cx - radius * 0.25, cy - radius * 0.3), radius * 1.5)
        grad_bg.setColorAt(0.0, c_top)
        grad_bg.setColorAt(1.0, c_bottom)

        p.setPen(QPen(border_col, 2.4))
        p.setBrush(grad_bg)
        p.drawEllipse(rect)

        if self._running:
            highlight = QColor(255, 255, 255, 60)
            p.setPen(QPen(highlight, 1.2))
            p.setBrush(Qt.NoBrush)
            inner_rect = QRectF(cx - radius + 4, cy - radius + 4, (radius - 4) * 2, (radius - 4) * 2)
            p.drawArc(inner_rect, 45 * 16, 90 * 16)

        fm_name = QFontMetrics(self._font_name)
        fm_time = QFontMetrics(self._font_time)
        fm_status = QFontMetrics(self._font_status)

        name_line_h = fm_name.height()
        time_h = fm_time.height()
        status_h = fm_status.height()

        n_lines = max(1, len(self._name_lines))
        total_h = (
            self._icon_size
            + 4
            + n_lines * name_line_h
            + 2
            + time_h
            + 2
            + status_h
        )

        y = cy - total_h / 2.0
        max_w = int(self._px * 0.68)

        icon_x = cx - self._icon_size / 2.0
        p.drawPixmap(int(icon_x), int(y), self._icon_pm)
        y += self._icon_size + 4

        p.setFont(self._font_name)
        p.setPen(text_main)
        for line in self._name_lines:
            line_rect = QRectF(cx - max_w / 2.0, y, max_w, name_line_h)
            p.drawText(line_rect, Qt.AlignCenter, line)
            y += name_line_h

        y += 2

        p.setFont(self._font_time)
        p.setPen(text_sub)
        time_rect = QRectF(cx - max_w / 2.0, y, max_w, time_h)
        p.drawText(time_rect, Qt.AlignCenter, self._time_text)
        y += time_h + 2

        p.setFont(self._font_status)
        p.setPen(text_sub)
        status_text = "…" if self._busy else ("ВКЛ" if self._running else "ВЫКЛ")
        status_rect = QRectF(cx - max_w / 2.0, y, max_w, status_h)
        p.drawText(status_rect, Qt.AlignCenter, status_text)

        p.end()


class AppListRow(QFrame):
    toggled = Signal(str)
    restart_requested = Signal(str)
    edit_requested = Signal(str)
    delete_requested = Signal(str)

    def __init__(self, app: dict, theme: dict, parent=None):
        super().__init__(parent)
        self.app = app
        self._theme = theme
        self._busy = False
        self._running = False
        self._start_time = None
        self._dim_target = 0.0
        self._dim_anim = 0.0

        self.setObjectName("Card")
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(58)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        h = QHBoxLayout(self)
        h.setContentsMargins(14, 8, 14, 8)
        h.setSpacing(12)

        self.icon_label = QLabel()
        self.icon_label.setFixedSize(36, 36)
        self.icon_label.setAlignment(Qt.AlignCenter)
        self.icon_label.setStyleSheet("background: transparent;")
        icon = get_file_icon(app.get("path", ""), 28)
        self.icon_label.setPixmap(icon.pixmap(28, 28))
        h.addWidget(self.icon_label)

        text_col = QVBoxLayout()
        text_col.setSpacing(2)
        self.name_label = QLabel(app["name"])
        self.time_label = QLabel("Выключено")
        self.name_label.setStyleSheet("background: transparent;")
        self.time_label.setStyleSheet("background: transparent;")
        text_col.addWidget(self.name_label)
        text_col.addWidget(self.time_label)
        h.addLayout(text_col, 1)

        self.status_label = QLabel("ВЫКЛ")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setMinimumWidth(60)
        self.status_label.setStyleSheet("background: transparent;")
        h.addWidget(self.status_label)

        self.toggle_btn = QPushButton("ВКЛ")
        self.toggle_btn.setFixedWidth(96)
        self.toggle_btn.clicked.connect(lambda: self.toggled.emit(self.app["id"]))
        h.addWidget(self.toggle_btn)

        self._opacity = QGraphicsOpacityEffect(self)
        self._opacity.setOpacity(1.0)
        self.setGraphicsEffect(self._opacity)

        self._update_colors()

    def step_animation(self) -> bool:
        if abs(self._dim_target - self._dim_anim) > 0.01:
            self._dim_anim += (self._dim_target - self._dim_anim) * 0.22
            self._opacity.setOpacity(1.0 - self._dim_anim * 0.72)
            return True
        self._dim_anim = self._dim_target
        self._opacity.setOpacity(1.0 - self._dim_anim * 0.72)
        return False

    def set_dimmed(self, dimmed: bool):
        self._dim_target = 1.0 if dimmed else 0.0
        self.setCursor(Qt.ArrowCursor if dimmed else Qt.PointingHandCursor)

    def apply_size(self, size_key: str):
        pass

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self._dim_target < 0.5 and not self._busy:
            self.toggled.emit(self.app["id"])
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton and self._dim_target < 0.5 and not self._busy:
            self.restart_requested.emit(self.app["id"])
        super().mouseDoubleClickEvent(event)

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        act_restart = menu.addAction("Перезапустить")
        menu.addSeparator()
        act_edit = menu.addAction("Редактировать")
        act_del = menu.addAction("Удалить")
        chosen = menu.exec(event.globalPos())
        if chosen == act_restart:
            self.restart_requested.emit(self.app["id"])
        elif chosen == act_edit:
            self.edit_requested.emit(self.app["id"])
        elif chosen == act_del:
            self.delete_requested.emit(self.app["id"])

    def set_busy(self, busy: bool):
        self._busy = busy
        self.toggle_btn.setEnabled(not busy)
        if busy:
            self.toggle_btn.setText("...")
        else:
            self._refresh_ui()

    def refresh_state(self, running_map: dict) -> bool:
        proc_name = (self.app.get("process") or "").strip().lower()
        start_time = running_map.get(proc_name) if proc_name else None
        was_running = self._running
        self._running = start_time is not None
        self._start_time = start_time

        if not self._busy and was_running != self._running:
            self._refresh_ui()

        if self._running and self._start_time:
            self.time_label.setText(f"Работает: {format_uptime(time.time() - self._start_time)}")
            try:
                cpu, ram = get_process_resource(proc_name)
                self.setToolTip(f"{self.app['name']}\nCPU: {cpu:.1f}%  |  RAM: {ram:.0f} МБ")
            except Exception:
                pass
        else:
            if was_running:
                self.time_label.setText("Выключено")
            self.setToolTip(self.app["name"])
        return self._running != was_running

    def _refresh_ui(self):
        if self._running:
            self.toggle_btn.setText("ВЫКЛ")
            self.toggle_btn.setObjectName("Danger")
            self.status_label.setText("ВКЛ")
        else:
            self.toggle_btn.setText("ВКЛ")
            self.toggle_btn.setObjectName("Green")
            self.status_label.setText("ВЫКЛ")
        self.toggle_btn.style().unpolish(self.toggle_btn)
        self.toggle_btn.style().polish(self.toggle_btn)
        self._update_colors()

    def _update_colors(self):
        t = self._theme
        card_hex = t.get("card", "#171e24")
        col, sub = _best_text_colors(card_hex)
        self.name_label.setStyleSheet(
            f"font-weight: 700; font-size: 14px; color: {col.name()}; background: transparent;"
        )
        self.time_label.setStyleSheet(
            f"color: {sub.name()}; font-size: 12px; background: transparent;"
        )
        self.status_label.setStyleSheet(
            f"color: {sub.name()}; font-weight: 700; font-size: 11px; background: transparent;"
        )

    def apply_theme_dict(self, theme: dict):
        self._theme = theme
        self._update_colors()


class HomeTab(QWidget):
    notify = Signal(str)
    apps_changed = Signal()
    edit_requested = Signal(str)
    scenario_run = Signal(str)

    def __init__(self, config: dict, parent=None):
        super().__init__(parent)
        self.config = config
        self.items: dict = {}
        self._circle_size = config.get("circle_size", "medium")
        self._view_mode = config.get("view_mode", "circles")
        self._cols = 4
        self._filter_text = ""

        self.setObjectName("Page")
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 14, 20, 14)
        root.setSpacing(10)

        dash = QFrame()
        dash.setObjectName("DashboardCard")
        dash.setFixedHeight(92)
        dash_layout = QHBoxLayout(dash)
        dash_layout.setContentsMargins(18, 12, 18, 12)
        dash_layout.setSpacing(16)

        left_col = QHBoxLayout()
        left_col.setSpacing(18)

        clock_col = QVBoxLayout()
        clock_col.setSpacing(2)
        self.clock_label = QLabel("00:00")
        self.clock_label.setObjectName("ClockBig")
        self.date_label = QLabel("")
        self.date_label.setObjectName("ClockDate")
        clock_col.addWidget(self.clock_label)
        clock_col.addWidget(self.date_label)
        left_col.addLayout(clock_col)

        stats_col = QVBoxLayout()
        stats_col.setSpacing(4)
        self.dash_active_label = QLabel("● Активно: 0")
        self.dash_active_label.setObjectName("DashStat")
        self.dash_total_label = QLabel("Всего: 0")
        self.dash_total_label.setObjectName("Muted")
        stats_col.addWidget(self.dash_active_label)
        stats_col.addWidget(self.dash_total_label)
        left_col.addLayout(stats_col)

        dash_layout.addLayout(left_col)
        dash_layout.addStretch()

        right_col = QVBoxLayout()
        right_col.setSpacing(8)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Поиск по кнопкам...")
        self.search_input.setMinimumWidth(190)
        self.search_input.setMaximumWidth(260)
        self.search_input.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.search_input.textChanged.connect(self._on_search)
        right_col.addWidget(self.search_input)

        quick_row = QHBoxLayout()
        quick_row.setSpacing(8)

        self.launch_all_btn = QPushButton("▶ Запустить всё")
        self.launch_all_btn.setObjectName("QuickBtn")
        self.launch_all_btn.clicked.connect(self._launch_all)

        self.close_all_btn = QPushButton("■ Закрыть всё")
        self.close_all_btn.setObjectName("QuickBtn")
        self.close_all_btn.clicked.connect(self._close_all)

        quick_row.addWidget(self.launch_all_btn)
        quick_row.addWidget(self.close_all_btn)
        right_col.addLayout(quick_row)

        dash_layout.addLayout(right_col)
        root.addWidget(dash)

        self.scenarios_bar = QWidget()
        self.scenarios_layout = QHBoxLayout(self.scenarios_bar)
        self.scenarios_layout.setContentsMargins(2, 0, 2, 0)
        self.scenarios_layout.setSpacing(8)
        self.scenarios_bar.hide()
        root.addWidget(self.scenarios_bar)

        self.empty_label = QLabel(
            "Пока нет приложений.\nНажмите «+» слева, чтобы добавить первую кнопку."
        )
        self.empty_label.setAlignment(Qt.AlignCenter)
        self.empty_label.setObjectName("Muted")
        self.empty_label.setStyleSheet("font-size: 15px; padding: 40px; background: transparent;")
        root.addWidget(self.empty_label, 1)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.scroll.verticalScrollBar().setSingleStep(24)
        self.scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        self.scroll_content = QWidget()
        self.scroll_content.setStyleSheet("background: transparent;")
        self.grid = QGridLayout(self.scroll_content)
        self.grid.setContentsMargins(6, 8, 10, 12)
        self.grid.setSpacing(8)
        self.grid.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.scroll.setWidget(self.scroll_content)
        root.addWidget(self.scroll, 1)

        self._update_clock()
        self.reload_apps()
        self.reload_scenarios()

        self.tick_timer = QTimer(self)
        self.tick_timer.timeout.connect(self._tick)
        self.tick_timer.start(1000)

        self.anim_timer = QTimer(self)
        self.anim_timer.timeout.connect(self._anim_step)
        self.anim_timer.start(45)

    def _play(self, kind: str):
        play_ui_sound(
            kind,
            self.config.get("sounds_enabled", True),
            int(self.config.get("sound_volume", 70)),
        )

    def reload_scenarios(self):
        while self.scenarios_layout.count():
            item = self.scenarios_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        scenarios = self.config.get("scenarios", [])
        if not scenarios:
            self.scenarios_bar.hide()
            return

        lbl = QLabel("Сценарии:")
        lbl.setObjectName("Muted")
        self.scenarios_layout.addWidget(lbl)

        for sc in scenarios:
            btn = QPushButton(f"▶ {sc.get('name', 'Сценарий')}")
            btn.setObjectName("QuickBtn")
            btn.clicked.connect(lambda _, sid=sc["id"]: self.scenario_run.emit(sid))
            self.scenarios_layout.addWidget(btn)

        self.scenarios_layout.addStretch()
        self.scenarios_bar.show()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._view_mode == "circles":
            width = self.scroll.viewport().width()
            cols = max(1, width // self._cell_size())
            if cols != self._cols:
                self._cols = cols
                self._relayout()

    def _anim_step(self):
        for item in self.items.values():
            item.step_animation()

    def _update_clock(self):
        now = datetime.now()
        self.clock_label.setText(now.strftime("%H:%M"))
        self.date_label.setText(
            f"{now.day} {MONTHS[now.month - 1]}, {WEEKDAYS[now.weekday()]}"
        )

    def _on_search(self, text: str):
        self._filter_text = (text or "").strip().lower()
        for item in self.items.values():
            name = (item.app.get("name") or "").lower()
            matched = (not self._filter_text) or (self._filter_text in name)
            item.set_dimmed(not matched)

    def _cell_size(self) -> int:
        return SIZES.get(self._circle_size, SIZES["medium"])["cell"]

    def _relayout(self):
        widgets = []
        while self.grid.count():
            item = self.grid.takeAt(0)
            w = item.widget()
            if w and isinstance(w, AppItem):
                widgets.append(w)

        for c in range(16):
            self.grid.setColumnStretch(c, 0)

        for i, w in enumerate(widgets):
            self.grid.addWidget(
                w, i // self._cols, i % self._cols,
                alignment=Qt.AlignTop | Qt.AlignHCenter,
            )

    def _clear_grid(self):
        while self.grid.count():
            item = self.grid.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
        for c in range(16):
            self.grid.setColumnStretch(c, 0)
        for r in range(64):
            self.grid.setRowStretch(r, 0)

    def reload_apps(self):
        self._clear_grid()

        self.items.clear()
        apps = self.config.get("apps", [])

        has_apps = len(apps) > 0
        self.empty_label.setVisible(not has_apps)
        self.scroll.setVisible(has_apps)

        theme = get_theme(self.config.get("theme", "dark"), self.config)

        if self._view_mode == "list":
            for i, app in enumerate(apps):
                item = AppListRow(app, theme)
                item.toggled.connect(self._toggle_app)
                item.restart_requested.connect(self._restart_app)
                item.edit_requested.connect(self.edit_requested.emit)
                item.delete_requested.connect(self._delete_app)
                self.grid.addWidget(item, i, 0)
                self.items[app["id"]] = item
            self.grid.setColumnStretch(0, 1)
        else:
            width = self.scroll.viewport().width()
            self._cols = max(1, width // self._cell_size())
            for i, app in enumerate(apps):
                item = AppItem(app, self._circle_size, theme=theme)
                item.toggled.connect(self._toggle_app)
                item.restart_requested.connect(self._restart_app)
                item.edit_requested.connect(self.edit_requested.emit)
                item.delete_requested.connect(self._delete_app)
                item.reorder_requested.connect(self._reorder_apps)
                self.grid.addWidget(
                    item, i // self._cols, i % self._cols,
                    alignment=Qt.AlignTop | Qt.AlignHCenter,
                )
                self.items[app["id"]] = item

        self._on_search(self.search_input.text())
        self.scroll.verticalScrollBar().setValue(0)
        self._tick()

    def set_circle_size(self, size_key: str):
        if size_key not in SIZES:
            return
        self._circle_size = size_key
        for item in self.items.values():
            item.apply_size(size_key)
        if self._view_mode == "circles":
            width = self.scroll.viewport().width()
            self._cols = max(1, width // self._cell_size())
            self._relayout()

    def set_view_mode(self, mode: str):
        if mode not in ("circles", "list"):
            return
        self._view_mode = mode
        self.reload_apps()

    def apply_theme_dict(self, theme: dict):
        for item in self.items.values():
            item.apply_theme_dict(theme)

    def apply_theme(self, theme_key: str):
        theme = get_theme(theme_key, self.config)
        self.apply_theme_dict(theme)

    def update_monitor_visibility(self, visible: bool):
        pass

    def _tick(self):
        self._update_clock()
        running_map = get_running_map()
        active = 0
        for item in self.items.values():
            item.refresh_state(running_map)
            if item._running:
                active += 1

        total = len(self.config.get("apps", []))
        self.dash_active_label.setText(f"● Активно: {active}")
        self.dash_total_label.setText(f"Всего: {total}")

    def _launch_all(self):
        self._play("toggle_on")
        apps = self.config.get("apps", [])
        if not apps:
            return

        def worker():
            rmap = get_running_map(force=True)
            started = 0
            for app in apps:
                proc = (app.get("process") or "").strip().lower()
                if proc and proc in rmap:
                    continue
                try:
                    launch_app(app)
                    started += 1
                    time.sleep(0.35)
                except Exception:
                    continue
            log_event(f"Запустить всё: запущено {started}")
            self.notify.emit(f"Запущено приложений: {started}")
            QTimer.singleShot(0, self._tick)

        threading.Thread(target=worker, daemon=True).start()

    def _close_all(self):
        self._play("toggle_off")
        apps = self.config.get("apps", [])
        if not apps:
            return

        def worker():
            rmap = get_running_map(force=True)
            closed = 0
            for app in apps:
                proc = (app.get("process") or "").strip().lower()
                if not proc or proc not in rmap:
                    continue
                try:
                    close_app(app)
                    closed += 1
                    time.sleep(0.25)
                except Exception:
                    continue
            log_event(f"Закрыть всё: остановлено {closed}")
            self.notify.emit(f"Остановлено приложений: {closed}")
            QTimer.singleShot(0, self._tick)

        threading.Thread(target=worker, daemon=True).start()

    def _reorder_apps(self, source_id: str, target_id: str):
        apps = self.config.get("apps", [])
        ids = [a["id"] for a in apps]
        if source_id not in ids or target_id not in ids:
            return
        src_idx = ids.index(source_id)
        tgt_idx = ids.index(target_id)
        moved = apps.pop(src_idx)
        apps.insert(tgt_idx, moved)
        save_config(self.config)
        self.reload_apps()
        self.notify.emit("Порядок сохранён")

    def _delete_app(self, app_id: str):
        apps = self.config.get("apps", [])
        app = next((a for a in apps if a["id"] == app_id), None)
        if not app:
            return
        self.config["apps"] = [a for a in apps if a["id"] != app_id]
        save_config(self.config)
        log_event(f"Удалено приложение: {app['name']}")
        self.reload_apps()
        self.apps_changed.emit()
        self.notify.emit(f"{app['name']} удалён")

    def trigger_app_by_id(self, app_id: str):
        self._toggle_app(app_id)

    def _toggle_app(self, app_id: str):
        app = next((a for a in self.config.get("apps", []) if a["id"] == app_id), None)
        item = self.items.get(app_id)
        if not app or not item:
            return

        item.set_busy(True)
        self._play("click")

        def worker():
            running_map = get_running_map(force=True)
            proc = (app.get("process") or "").strip().lower()
            was_running = bool(proc and proc in running_map)

            try:
                if was_running:
                    close_app(app)
                    msg = f"{app['name']} остановлен"
                    log_event(msg)
                    self._play("toggle_off")
                else:
                    dep = (app.get("depends_on") or "").strip().lower()
                    if dep and dep not in running_map:
                        deadline = time.time() + 20.0
                        while time.time() < deadline:
                            if dep in get_running_map(force=True):
                                break
                            time.sleep(0.25)
                    launch_app(app)
                    msg = f"{app['name']} открыт (от админа)"
                    log_event(msg)
                    self._play("toggle_on")

                if proc:
                    deadline = time.time() + 2.5
                    while time.time() < deadline:
                        rmap = get_running_map(force=True)
                        now_running = proc in rmap
                        if now_running != was_running:
                            break
                        time.sleep(0.15)
            except Exception as e:
                msg = f"Ошибка ({app['name']}): {e}"
                log_event(msg)
                self._play("error")

            item.set_busy(False)
            self.notify.emit(msg)
            QTimer.singleShot(0, self._tick)

        threading.Thread(target=worker, daemon=True).start()

    def _restart_app(self, app_id: str):
        app = next((a for a in self.config.get("apps", []) if a["id"] == app_id), None)
        item = self.items.get(app_id)
        if not app or not item:
            return

        item.set_busy(True)

        def worker():
            proc = (app.get("process") or "").strip().lower()
            try:
                if proc and proc in get_running_map(force=True):
                    close_app(app)
                    deadline = time.time() + 3.0
                    while time.time() < deadline:
                        if proc not in get_running_map(force=True):
                            break
                        time.sleep(0.15)
                launch_app(app)
                deadline = time.time() + 2.5
                while time.time() < deadline:
                    if not proc or proc in get_running_map(force=True):
                        break
                    time.sleep(0.15)
                msg = f"{app['name']} перезапущен"
            except Exception as e:
                msg = f"Ошибка перезапуска ({app['name']}): {e}"
            log_event(msg)
            item.set_busy(False)
            self.notify.emit(msg)
            QTimer.singleShot(0, self._tick)

        threading.Thread(target=worker, daemon=True).start()