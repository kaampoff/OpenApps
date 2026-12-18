from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QPushButton

from core.theme import THEMES


class NavButton(QPushButton):
    theme_needed = Signal(str)

    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self._theme_key = "dark"
        self.setObjectName("NavBtn")
        self.setCheckable(True)
        self.setFixedHeight(50)
        self.setCursor(Qt.PointingHandCursor)
        self.setProperty("active", "false")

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

        if not self.isChecked():
            return

        t = THEMES.get(self._theme_key, THEMES["dark"])
        color = QColor(t["accent"])

        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(color, 2.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)

        # волнистая «заколка» справа от активного пункта
        x = self.width() - 16
        y = 11
        h = self.height() - 22
        path = QPainterPath()
        path.moveTo(x, y)
        path.cubicTo(x + 5, y + h * 0.18, x - 5, y + h * 0.35, x + 2, y + h * 0.5)
        path.cubicTo(x + 6, y + h * 0.65, x - 4, y + h * 0.82, x, y + h)
        p.drawPath(path)
        p.end()