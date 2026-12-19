import math
import random

from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import QWidget


class BackgroundAnimation(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self.setAttribute(Qt.WA_TranslucentBackground, True)

        self._colors = ["#c6ff00", "#ffd84d", "#9dff00"]
        self._dark_base = True
        self._enabled = True
        self._phase = 0.0
        self._orbs = []

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._step)
        self._timer.start(33)

    def set_theme(self, colors: list[str], dark_base: bool):
        self._colors = list(colors) if colors else ["#c6ff00", "#ffd84d"]
        self._dark_base = dark_base
        self.update()

    def set_animation_enabled(self, enabled: bool):
        self._enabled = enabled
        self.setVisible(enabled)

    def _step(self):
        if not self.isVisible() or not self._enabled:
            return
        self._phase += 0.018
        w = max(1, self.width())
        h = max(1, self.height())
        target = max(12, min(24, int((w * h) / 38000)))
        while len(self._orbs) < target:
            self._orbs.append(self._new_orb(w, h, random_pos=True))
        if len(self._orbs) > target + 5:
            self._orbs = self._orbs[:target]

        for orb in self._orbs:
            orb["x"] += orb["vx"] + math.sin(self._phase + orb["phase"]) * 0.35
            orb["y"] += orb["vy"] + math.cos(self._phase * 0.7 + orb["phase"]) * 0.25
            if orb["x"] < -40:
                orb["x"] = w + 30
            elif orb["x"] > w + 40:
                orb["x"] = -30
            if orb["y"] < -40:
                orb["y"] = h + 30
            elif orb["y"] > h + 40:
                orb["y"] = -30

        self.update()

    @staticmethod
    def _new_orb(w: int, h: int, random_pos: bool = False) -> dict:
        return {
            "x": random.uniform(0, w) if random_pos else random.uniform(-40, w + 40),
            "y": random.uniform(0, h) if random_pos else random.uniform(-40, h + 40),
            "r": random.uniform(55, 170),
            "vx": random.uniform(-0.35, 0.35),
            "vy": random.uniform(-0.28, 0.28),
            "phase": random.uniform(0, 6.28),
            "alpha": random.uniform(16, 38),
            "color": random.choice([0, 1, 2]),
        }

    def paintEvent(self, event):
        if not self._enabled or not self._colors:
            return

        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        w = self.width()
        h = self.height()

        wave_alpha = 28 if self._dark_base else 34
        for idx in range(3):
            color = QColor(self._colors[idx % len(self._colors)])
            color.setAlpha(wave_alpha)
            p.setPen(QPen(color, 1.6))
            path_points = []
            base_y = h * (0.28 + idx * 0.22)
            amp = 26 + idx * 14
            freq = 0.006 + idx * 0.002
            shift = self._phase * (0.7 + idx * 0.3)
            for x in range(0, w + 24, 24):
                y = base_y + math.sin(x * freq + shift) * amp + math.cos(x * freq * 0.5 - shift) * 12
                path_points.append(QPointF(x, y))
            for i in range(len(path_points) - 1):
                p.drawLine(path_points[i], path_points[i + 1])

        p.setPen(Qt.NoPen)
        for orb in self._orbs:
            col = QColor(self._colors[orb["color"] % len(self._colors)])
            col.setAlpha(int(orb["alpha"] * (1.15 if self._dark_base else 0.75)))
            grad = QRadialGradient(QPointF(orb["x"], orb["y"]), orb["r"])
            grad.setColorAt(0.0, col)
            trans = QColor(col)
            trans.setAlpha(0)
            grad.setColorAt(1.0, trans)
            p.setBrush(grad)
            p.drawEllipse(QPointF(orb["x"], orb["y"]), orb["r"], orb["r"])

        p.end()