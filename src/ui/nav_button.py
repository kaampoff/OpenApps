import math

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QPushButton

from core.theme import THEMES


class NavButton(QPushButton):
    def __init__(self, icon_name: str, tooltip: str, parent=None):
        super().__init__(parent)
        self.icon_name = icon_name
        self._theme_key = "dark"

        self.setObjectName("NavBtn")
        self.setCheckable(True)
        self.setFixedHeight(56)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(tooltip)
        self.setProperty("active", "false")
        self.setText("")

    def set_active(self, active: bool):
        self.setChecked(active)
        self.setProperty("active", "true" if active else "false")
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    def set_theme(self, theme_key: str):
        self._theme_key = theme_key
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)

        t = THEMES.get(self._theme_key, THEMES["dark"])
        color = QColor(t["text"])
        accent = QColor(t["accent"])

        cx = self.width() / 2
        cy = self.height() / 2

        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(color, 2.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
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

        elif self.icon_name == "settings":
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
            p.setPen(QPen(accent, 2.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            x = self.width() - 16
            y = 12
            h = self.height() - 24
            path = QPainterPath()
            path.moveTo(x, y)
            path.cubicTo(x + 5, y + h * 0.18, x - 5, y + h * 0.35, x + 2, y + h * 0.5)
            path.cubicTo(x + 6, y + h * 0.65, x - 4, y + h * 0.82, x, y + h)
            p.drawPath(path)

        p.end()