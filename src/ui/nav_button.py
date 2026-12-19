import math

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QPushButton

from core.theme import THEMES, hex_to_rgb


def _rel_luminance(hex_color: str) -> float:
    r, g, b = [c / 255.0 for c in hex_to_rgb(hex_color)]

    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def _best_icon_color(bg_hex: str) -> QColor:
    lum = _rel_luminance(bg_hex)
    c_white = 1.05 / (lum + 0.05)
    c_dark = (lum + 0.05) / 0.056
    if c_dark >= c_white:
        return QColor("#12161a")
    return QColor("#f5f7fa")


class NavButton(QPushButton):
    def __init__(self, icon_name: str, tooltip: str, parent=None):
        super().__init__(parent)
        self.icon_name = icon_name
        self._theme = THEMES["dark"]
        self._hover_target = 0.0
        self._hover_anim = 0.0

        self.setObjectName("NavBtn")
        self.setCheckable(True)
        self.setFixedHeight(52)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(tooltip)
        self.setProperty("active", "false")
        self.setText("")

        self._anim_timer = QTimer(self)
        self._anim_timer.timeout.connect(self._step)
        self._anim_timer.start(45)

    def set_active(self, active: bool):
        self.setChecked(active)
        self.setProperty("active", "true" if active else "false")
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    def set_theme_dict(self, theme: dict):
        self._theme = theme
        self.update()

    def set_theme(self, theme_key: str):
        self._theme = THEMES.get(theme_key, THEMES["dark"])
        self.update()

    def enterEvent(self, event):
        self._hover_target = 1.0
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hover_target = 0.0
        super().leaveEvent(event)

    def _step(self):
        active = False
        if abs(self._hover_target - self._hover_anim) > 0.01:
            self._hover_anim += (self._hover_target - self._hover_anim) * 0.3
            active = True
        else:
            self._hover_anim = self._hover_target

        if self.isChecked():
            active = True

        if active and self.isVisible():
            self.update()

    def paintEvent(self, event):
        super().paintEvent(event)

        t = self._theme
        sidebar_hex = t.get("sidebar", "#10151a")
        color = _best_icon_color(sidebar_hex)
        accent = QColor(t.get("accent", "#c6ff00"))

        cx = self.width() / 2.0
        cy = self.height() / 2.0

        scale = 1.0 + 0.08 * self._hover_anim

        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(cx, cy)
        p.scale(scale, scale)
        p.translate(-cx, -cy)

        p.setPen(QPen(color, 2.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)

        if self.icon_name == "home":
            p.drawLine(QPointF(cx - 11, cy - 1), QPointF(cx, cy - 11))
            p.drawLine(QPointF(cx, cy - 11), QPointF(cx + 11, cy - 1))
            p.drawLine(QPointF(cx - 8, cy - 2), QPointF(cx - 8, cy + 10))
            p.drawLine(QPointF(cx + 8, cy - 2), QPointF(cx + 8, cy + 10))
            p.drawLine(QPointF(cx - 8, cy + 10), QPointF(cx + 8, cy + 10))
            p.drawLine(QPointF(cx - 2.5, cy + 10), QPointF(cx - 2.5, cy + 3))
            p.drawLine(QPointF(cx + 2.5, cy + 10), QPointF(cx + 2.5, cy + 3))

        elif self.icon_name == "add":
            p.drawLine(QPointF(cx - 10, cy), QPointF(cx + 10, cy))
            p.drawLine(QPointF(cx, cy - 10), QPointF(cx, cy + 10))

        elif self.icon_name == "scenario":
            path = QPainterPath()
            path.moveTo(cx - 6, cy - 8)
            path.lineTo(cx + 9, cy)
            path.lineTo(cx - 6, cy + 8)
            path.closeSubpath()
            p.setBrush(color)
            p.setPen(Qt.NoPen)
            p.drawPath(path)

        elif self.icon_name == "settings":
            p.setPen(QPen(color, 2.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QPointF(cx, cy), 4.2, 4.2)
            outer_r = 10.5
            inner_r = 7.2
            teeth = 8
            for i in range(teeth):
                angle = i * (2 * math.pi / teeth)
                x1 = cx + math.cos(angle) * inner_r
                y1 = cy + math.sin(angle) * inner_r
                x2 = cx + math.cos(angle) * outer_r
                y2 = cy + math.sin(angle) * outer_r
                p.drawLine(QPointF(x1, y1), QPointF(x2, y2))
            p.drawEllipse(QPointF(cx, cy), outer_r, outer_r)

        if self.isChecked():
            p.resetTransform()
            bar_w = 3.0
            bar_h = 22.0
            bar_x = self.width() - 11.0 - bar_w / 2.0
            bar_y = (self.height() - bar_h) / 2.0
            bar_rect = QRectF(bar_x, bar_y, bar_w, bar_h)

            p.setPen(Qt.NoPen)
            p.setBrush(accent)
            p.drawRoundedRect(bar_rect, bar_w / 2.0, bar_w / 2.0)

        p.end()