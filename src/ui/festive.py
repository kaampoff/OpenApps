import math
import random

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import QWidget

BULB_COLORS = [
    "#ff3b30",
    "#ffd60a",
    "#30d158",
    "#0a84ff",
    "#ff9f0a",
    "#64d2ff",
]


class GarlandWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(28)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self._phase = 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._step)
        self._timer.start(160)

    def _step(self):
        if self.isVisible():
            self._phase = (self._phase + 1) % 6
            self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w = self.width()
        h = self.height()
        if w <= 0 or h <= 0:
            return

        p.setPen(QPen(QColor("#3a4a42"), 2))
        p.drawLine(0, 8, w, 10)

        count = max(8, w // 42)
        step = w / max(1, count - 1)

        for i in range(count):
            x = i * step
            y = 8 + (i % 2) * 4
            color_hex = BULB_COLORS[i % len(BULB_COLORS)]
            active = ((i + self._phase) % 3) != 0
            glow = QRadialGradient(QPointF(x, y + 4), 14)
            col = QColor(color_hex)

            if active:
                col.setAlpha(255)
                glow.setColorAt(0.0, QColor(col.red(), col.green(), col.blue(), 170))
                glow.setColorAt(1.0, QColor(col.red(), col.green(), col.blue(), 0))
            else:
                col.setAlpha(90)
                glow.setColorAt(0.0, QColor(col.red(), col.green(), col.blue(), 40))
                glow.setColorAt(1.0, QColor(col.red(), col.green(), col.blue(), 0))

            p.setPen(Qt.NoPen)
            p.setBrush(glow)
            p.drawEllipse(QPointF(x, y + 4), 11, 11)
            p.setBrush(col)
            p.drawEllipse(QPointF(x, y + 4), 4.5, 5.5)

        p.end()


class SnowOverlay(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self._flakes = []
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(33)

    def _ensure_flakes(self):
        w = max(1, self.width())
        h = max(1, self.height())
        target = max(35, min(95, int((w * h) / 9000)))
        while len(self._flakes) < target:
            self._flakes.append(self._new_flake(w, h, random_y=True))
        if len(self._flakes) > target + 15:
            self._flakes = self._flakes[:target]

    @staticmethod
    def _new_flake(w: int, h: int, random_y: bool = False) -> dict:
        return {
            "x": random.uniform(0, w),
            "y": random.uniform(0, h) if random_y else random.uniform(-20, 0),
            "r": random.uniform(1.2, 3.4),
            "speed": random.uniform(0.7, 2.1),
            "drift": random.uniform(-0.4, 0.4),
            "phase": random.uniform(0, 6.28),
            "alpha": random.uniform(95, 210),
        }

    def _tick(self):
        if not self.isVisible():
            return
        w = max(1, self.width())
        h = max(1, self.height())
        self._ensure_flakes()

        for f in self._flakes:
            f["y"] += f["speed"]
            f["phase"] += 0.03
            f["x"] += f["drift"] + 0.35 * math.sin(f["phase"])

            if f["y"] > h + 10:
                f.update(self._new_flake(w, h, random_y=False))
            if f["x"] < -10:
                f["x"] = w + 5
            elif f["x"] > w + 10:
                f["x"] = -5

        self.update()

    def paintEvent(self, event):
        if not self.isVisible():
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        for f in self._flakes:
            p.setBrush(QColor(255, 255, 255, int(f["alpha"])))
            p.drawEllipse(QRectF(f["x"], f["y"], f["r"] * 2, f["r"] * 2))
        p.end()