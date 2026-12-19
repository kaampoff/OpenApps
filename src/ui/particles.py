import random

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QWidget


class ParticleOverlay(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self._particles = []
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._step)
        self._timer.start(30)

    def burst(self, x: float, y: float, colors: list[str], count: int = 18):
        if not colors:
            colors = ["#c6ff00", "#ffffff"]
        for _ in range(count):
            angle = random.uniform(0, 6.283)
            speed = random.uniform(2.2, 6.5)
            self._particles.append({
                "x": x,
                "y": y,
                "vx": __import__("math").cos(angle) * speed,
                "vy": __import__("math").sin(angle) * speed - 1.5,
                "life": random.uniform(0.6, 1.15),
                "size": random.uniform(2.5, 6.0),
                "color": random.choice(colors),
            })
        self.update()

    def _step(self):
        if not self._particles:
            return
        alive = []
        for pt in self._particles:
            pt["x"] += pt["vx"]
            pt["y"] += pt["vy"]
            pt["vy"] += 0.16
            pt["vx"] *= 0.985
            pt["life"] -= 0.035
            if pt["life"] > 0:
                alive.append(pt)
        self._particles = alive
        self.update()

    def paintEvent(self, event):
        if not self._particles:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        for pt in self._particles:
            col = QColor(pt["color"])
            col.setAlpha(int(255 * max(0.0, min(1.0, pt["life"]))))
            p.setBrush(col)
            s = pt["size"] * max(0.3, pt["life"])
            p.drawEllipse(QRectF(pt["x"] - s / 2, pt["y"] - s / 2, s, s))
        p.end()