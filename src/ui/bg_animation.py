import math
import random

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF, QRadialGradient
from PySide6.QtWidgets import QWidget

from core.theme import hex_to_rgb

BG_ANIMATIONS = [
    ("particles_waves", "Частицы и волны"),
    ("aurora", "Северное сияние"),
    ("stars", "Звёздное небо"),
    ("constellation", "Созвездия"),
    ("bubbles", "Пузырьки"),
    ("fireflies", "Светлячки"),
    ("matrix", "Матрица"),
    ("neon_grid", "Неоновая сетка"),
    ("diagonal_rain", "Косой дождь"),
    ("pulse_rings", "Пульсирующие круги"),
    ("meteor", "Метеоритный поток"),
    ("dots_wave", "Волна из точек"),
    ("hex", "Гексагоны"),
    ("spiral", "Спираль"),
    ("circles_orbit", "Орбиты"),
    ("triangles", "Треугольники"),
    ("smoke", "Дым и туман"),
    ("plasma", "Плазма"),
    ("lissajous", "Фигуры Лиссажу"),
    ("confetti", "Конфетти"),
    ("none", "Без анимации"),
]


def _c(hex_color: str, alpha: int) -> QColor:
    r, g, b = hex_to_rgb(hex_color)
    c = QColor(r, g, b)
    c.setAlpha(alpha)
    return c


class BackgroundAnimation(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self.setAttribute(Qt.WA_TranslucentBackground, True)

        self._colors = ["#c6ff00", "#ffd84d", "#9dff00"]
        self._dark_base = True
        self._enabled = True
        self._mode = "particles_waves"
        self._phase = 0.0
        self._orbs = []
        self._particles = []
        self._matrix_cols = []
        self._hex_cells = []

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._step)
        self._timer.start(50)

    def set_theme(self, colors: list[str], dark_base: bool):
        self._colors = list(colors) if colors else ["#c6ff00", "#ffd84d"]
        self._dark_base = dark_base
        self.update()

    def set_mode(self, mode: str):
        self._mode = mode or "particles_waves"
        self._orbs.clear()
        self._particles.clear()
        self._matrix_cols.clear()
        self._hex_cells.clear()
        self.update()

    def set_animation_enabled(self, enabled: bool):
        self._enabled = enabled
        self.setVisible(enabled)
        if enabled:
            self._timer.start(50)
        else:
            self._timer.stop()

    def _step(self):
        if not self.isVisible() or not self._enabled or self._mode == "none":
            return
        self._phase += 0.03
        w = max(1, self.width())
        h = max(1, self.height())

        mode = self._mode
        if mode in ("particles_waves", "constellation", "stars"):
            target_p = max(14, min(34, int((w * h) / 46000)))
            while len(self._particles) < target_p:
                self._particles.append(self._new_particle(w, h, True))
            if len(self._particles) > target_p:
                self._particles = self._particles[:target_p]
            for pt in self._particles:
                pt["x"] += pt["vx"] + math.sin(self._phase + pt["phase"]) * 0.18
                pt["y"] += pt["vy"]
                if pt["x"] < -10:
                    pt["x"] = w + 10
                elif pt["x"] > w + 10:
                    pt["x"] = -10
                if pt["y"] < -10:
                    pt["y"] = h + 10
                elif pt["y"] > h + 10:
                    pt["y"] = -10

        elif mode in ("aurora", "smoke", "plasma"):
            target_o = 7
            while len(self._orbs) < target_o:
                self._orbs.append(self._new_orb(w, h, True))
            if len(self._orbs) > target_o:
                self._orbs = self._orbs[:target_o]
            for orb in self._orbs:
                orb["x"] += orb["vx"] + math.sin(self._phase * 0.6 + orb["phase"]) * 0.4
                orb["y"] += orb["vy"]
                if orb["x"] < -80:
                    orb["x"] = w + 70
                elif orb["x"] > w + 80:
                    orb["x"] = -70

        elif mode in ("bubbles", "fireflies", "diagonal_rain", "meteor", "confetti"):
            target_p = max(22, min(60, int((w * h) / 28000)))
            while len(self._particles) < target_p:
                self._particles.append(self._new_fall_particle(w, h, mode))
            if len(self._particles) > target_p:
                self._particles = self._particles[:target_p]
            for pt in self._particles:
                pt["x"] += pt["vx"]
                pt["y"] += pt["vy"]
                if pt["y"] > h + 20 or pt["y"] < -20 or pt["x"] > w + 20 or pt["x"] < -20:
                    pt.update(self._new_fall_particle(w, h, mode))

        elif mode == "matrix":
            col_w = 18
            n_cols = max(1, w // col_w)
            while len(self._matrix_cols) < n_cols:
                self._matrix_cols.append(random.uniform(0, h))
            if len(self._matrix_cols) > n_cols:
                self._matrix_cols = self._matrix_cols[:n_cols]
            for i in range(n_cols):
                self._matrix_cols[i] += random.uniform(2.0, 5.5)
                if self._matrix_cols[i] > h + 120:
                    self._matrix_cols[i] = random.uniform(-200, -20)

        elif mode == "hex":
            cell = 34
            nx = max(1, w // cell + 2)
            ny = max(1, h // cell + 2)
            need = nx * ny
            while len(self._hex_cells) < need:
                idx = len(self._hex_cells)
                self._hex_cells.append({
                    "x": (idx % nx) * cell,
                    "y": (idx // nx) * cell,
                    "phase": random.uniform(0, 6.28),
                })
            if len(self._hex_cells) > need:
                self._hex_cells = self._hex_cells[:need]

        self.update()

    @staticmethod
    def _new_orb(w: int, h: int, random_pos: bool = False) -> dict:
        return {
            "x": random.uniform(0, w) if random_pos else random.uniform(-50, w + 50),
            "y": random.uniform(0, h) if random_pos else random.uniform(-50, h + 50),
            "r": random.uniform(80, 200),
            "vx": random.uniform(-0.35, 0.35),
            "vy": random.uniform(-0.22, 0.22),
            "phase": random.uniform(0, 6.28),
            "alpha": random.uniform(16, 36),
            "color": random.choice([0, 1, 2]),
        }

    @staticmethod
    def _new_particle(w: int, h: int, random_pos: bool = False) -> dict:
        return {
            "x": random.uniform(0, w) if random_pos else random.uniform(-10, w + 10),
            "y": random.uniform(0, h) if random_pos else random.uniform(-10, h + 10),
            "vx": random.uniform(-0.24, 0.24),
            "vy": random.uniform(-0.18, 0.18),
            "r": random.uniform(1.2, 2.6),
            "phase": random.uniform(0, 6.28),
            "alpha": random.uniform(90, 190),
            "color": random.choice([0, 1, 2]),
        }

    def _new_fall_particle(self, w: int, h: int, mode: str) -> dict:
        if mode == "diagonal_rain":
            return {
                "x": random.uniform(-100, w),
                "y": random.uniform(-h, h),
                "vx": random.uniform(2.0, 4.5),
                "vy": random.uniform(3.5, 7.0),
                "r": random.uniform(1.2, 2.2),
                "len": random.uniform(12, 28),
                "color": random.choice([0, 1, 2]),
            }
        if mode == "meteor":
            return {
                "x": random.uniform(-150, w),
                "y": random.uniform(-100, h * 0.5),
                "vx": random.uniform(5.0, 9.0),
                "vy": random.uniform(2.5, 4.5),
                "r": random.uniform(1.4, 2.4),
                "len": random.uniform(40, 95),
                "color": random.choice([0, 1, 2]),
            }
        if mode == "confetti":
            return {
                "x": random.uniform(0, w),
                "y": random.uniform(-h, 0),
                "vx": random.uniform(-1.2, 1.2),
                "vy": random.uniform(1.5, 3.8),
                "r": random.uniform(3.0, 6.5),
                "len": random.uniform(4, 9),
                "color": random.choice([0, 1, 2]),
            }
        return {
            "x": random.uniform(0, w),
            "y": random.uniform(0, h),
            "vx": random.uniform(-0.4, 0.4),
            "vy": random.uniform(-1.4, -0.4) if mode == "bubbles" else random.uniform(-0.5, 0.5),
            "r": random.uniform(2.0, 6.0) if mode == "bubbles" else random.uniform(1.5, 3.0),
            "len": 0,
            "color": random.choice([0, 1, 2]),
        }

    def paintEvent(self, event):
        if not self._enabled or self._mode == "none" or not self._colors:
            return

        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w = max(1, self.width())
        h = max(1, self.height())
        mode = self._mode
        dark = self._dark_base
        cols = self._colors
        ph = self._phase

        if mode == "particles_waves":
            self._paint_grid(p, w, h, dark, ph)
            self._paint_waves(p, w, h, cols, dark, ph, 3)
            self._paint_orbs_simple(p, w, h, cols, dark)
            self._paint_particles_simple(p, cols, dark)
            self._paint_links(p, cols, dark)

        elif mode == "constellation":
            self._paint_particles_simple(p, cols, dark)
            self._paint_links(p, cols, dark, 180)

        elif mode == "stars":
            self._paint_particles_simple(p, cols, dark, twinkle=True)

        elif mode == "aurora":
            self._paint_aurora(p, w, h, cols, dark, ph)
            self._paint_orbs_simple(p, w, h, cols, dark)

        elif mode == "bubbles":
            for pt in self._particles:
                col = _c(cols[pt["color"] % len(cols)], 130)
                p.setPen(QPen(col, 1.4))
                p.setBrush(_c(cols[pt["color"] % len(cols)], 22))
                p.drawEllipse(QPointF(pt["x"], pt["y"]), pt["r"], pt["r"])

        elif mode == "fireflies":
            for pt in self._particles:
                a = int(110 + 90 * (0.5 + 0.5 * math.sin(ph * 2.5 + pt["x"] * 0.02 + pt["y"] * 0.02)))
                col = cols[pt["color"] % len(cols)]
                g = QRadialGradient(QPointF(pt["x"], pt["y"]), pt["r"] * 4.5)
                g.setColorAt(0.0, _c(col, a))
                g.setColorAt(1.0, _c(col, 0))
                p.setPen(Qt.NoPen)
                p.setBrush(g)
                p.drawEllipse(QPointF(pt["x"], pt["y"]), pt["r"] * 4.5, pt["r"] * 4.5)

        elif mode == "matrix":
            col_w = 18
            for i, y_pos in enumerate(self._matrix_cols):
                col = cols[i % len(cols)]
                x = i * col_w
                for k in range(6):
                    yy = y_pos - k * 16
                    if -20 <= yy <= h + 20:
                        alpha = max(0, 180 - k * 28)
                        p.setPen(_c(col, alpha))
                        p.drawText(QRectF(x, yy, 16, 14), Qt.AlignCenter, "01"[k % 2])

        elif mode == "neon_grid":
            self._paint_grid(p, w, h, dark, ph, alpha_boost=True)
            self._paint_waves(p, w, h, cols, dark, ph, 2)

        elif mode == "diagonal_rain":
            for pt in self._particles:
                col = _c(cols[pt["color"] % len(cols)], 130)
                p.setPen(QPen(col, pt["r"]))
                p.drawLine(
                    QPointF(pt["x"], pt["y"]),
                    QPointF(pt["x"] - pt["vx"] * 3, pt["y"] - pt["vy"] * 3),
                )

        elif mode == "pulse_rings":
            cx, cy = w * 0.5, h * 0.5
            max_r = math.hypot(w, h) * 0.55
            for i in range(6):
                frac = ((ph * 0.25 + i / 6.0) % 1.0)
                r = frac * max_r
                alpha = int((1.0 - frac) * 140)
                col = _c(cols[i % len(cols)], alpha)
                p.setPen(QPen(col, 2.0))
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(QPointF(cx, cy), r, r)

        elif mode == "meteor":
            for pt in self._particles:
                col = _c(cols[pt["color"] % len(cols)], 170)
                p.setPen(QPen(col, pt["r"], Qt.SolidLine, Qt.RoundCap))
                p.drawLine(
                    QPointF(pt["x"], pt["y"]),
                    QPointF(pt["x"] - pt["len"], pt["y"] - pt["len"] * 0.5),
                )

        elif mode == "dots_wave":
            step = 28
            for x in range(0, w + step, step):
                for y in range(0, h + step, step):
                    v = math.sin((x * 0.012) + ph) * math.cos((y * 0.012) - ph * 0.8)
                    r = 1.2 + 2.2 * (0.5 + 0.5 * v)
                    alpha = int(45 + 105 * (0.5 + 0.5 * v))
                    p.setPen(Qt.NoPen)
                    p.setBrush(_c(cols[0], alpha))
                    p.drawEllipse(QPointF(x, y), r, r)

        elif mode == "hex":
            for cell in self._hex_cells:
                cx = cell["x"]
                cy = cell["y"]
                s = 11.0 + 2.0 * math.sin(ph + cell["phase"])
                poly = QPolygonF([
                    QPointF(cx + s * math.cos(a), cy + s * math.sin(a))
                    for a in [math.radians(60 * k) for k in range(6)]
                ])
                alpha = int(35 + 55 * (0.5 + 0.5 * math.sin(ph * 1.5 + cell["phase"])))
                p.setPen(QPen(_c(cols[0], alpha), 1.2))
                p.setBrush(Qt.NoBrush)
                p.drawPolygon(poly)

        elif mode == "spiral":
            cx, cy = w * 0.5, h * 0.5
            p.setPen(Qt.NoPen)
            for i in range(140):
                t = i / 140.0
                angle = t * 16.0 + ph
                r = t * min(w, h) * 0.48
                x = cx + math.cos(angle) * r
                y = cy + math.sin(angle) * r
                col = _c(cols[i % len(cols)], int(90 + 120 * (1.0 - t)))
                p.setBrush(col)
                p.drawEllipse(QPointF(x, y), 2.0, 2.0)

        elif mode == "circles_orbit":
            cx, cy = w * 0.5, h * 0.5
            p.setPen(QPen(_c(cols[0], 45), 1.2))
            p.setBrush(Qt.NoBrush)
            for r in (min(w, h) * 0.18, min(w, h) * 0.30, min(w, h) * 0.42):
                p.drawEllipse(QPointF(cx, cy), r, r)
            p.setPen(Qt.NoPen)
            for idx, (rad_f, spd, size) in enumerate(((0.18, 1.2, 4.5), (0.30, -0.8, 5.5), (0.42, 0.5, 6.5))):
                r = min(w, h) * rad_f
                a = ph * spd + idx * 2.1
                x = cx + math.cos(a) * r
                y = cy + math.sin(a) * r
                p.setBrush(_c(cols[idx % len(cols)], 210))
                p.drawEllipse(QPointF(x, y), size, size)

        elif mode == "triangles":
            cx, cy = w * 0.5, h * 0.5
            for i in range(5):
                r = min(w, h) * (0.12 + i * 0.085)
                rot = ph * (0.4 if i % 2 == 0 else -0.35) + i
                pts = [
                    QPointF(
                        cx + r * math.cos(rot + k * 2 * math.pi / 3),
                        cy + r * math.sin(rot + k * 2 * math.pi / 3),
                    )
                    for k in range(3)
                ]
                p.setPen(QPen(_c(cols[i % len(cols)], 95), 1.6))
                p.setBrush(Qt.NoBrush)
                p.drawPolygon(QPolygonF(pts))

        elif mode == "smoke":
            self._paint_orbs_simple(p, w, h, cols, dark, alpha_boost=True)

        elif mode == "plasma":
            cols_n, rows_n = 12, 8
            for ix in range(cols_n):
                for iy in range(rows_n):
                    x = (ix + 0.5) * w / cols_n
                    y = (iy + 0.5) * h / rows_n
                    v = (
                        math.sin(ix * 0.6 + ph)
                        + math.cos(iy * 0.7 - ph)
                        + math.sin((ix + iy) * 0.4 + ph * 0.5)
                    )
                    v = (v + 3.0) / 6.0
                    r = 18 + 22 * v
                    g = QRadialGradient(QPointF(x, y), r)
                    col = cols[int(v * (len(cols) - 1)) % len(cols)]
                    g.setColorAt(0.0, _c(col, 55))
                    g.setColorAt(1.0, _c(col, 0))
                    p.setPen(Qt.NoPen)
                    p.setBrush(g)
                    p.drawEllipse(QPointF(x, y), r, r)

        elif mode == "lissajous":
            cx, cy = w * 0.5, h * 0.5
            ax, ay = w * 0.36, h * 0.36
            pts = []
            for i in range(220):
                t = i / 220.0 * 2 * math.pi
                x = cx + math.sin(3 * t + ph) * ax
                y = cy + math.sin(2 * t) * ay
                pts.append(QPointF(x, y))
            for i in range(len(pts) - 1):
                col = _c(cols[i % len(cols)], 100 + int(100 * (i / len(pts))))
                p.setPen(QPen(col, 1.8))
                p.drawLine(pts[i], pts[i + 1])

        elif mode == "confetti":
            for pt in self._particles:
                col = _c(cols[pt["color"] % len(cols)], 200)
                p.setPen(Qt.NoPen)
                p.setBrush(col)
                p.drawRoundedRect(QRectF(pt["x"], pt["y"], pt["len"], pt["r"]), 2, 2)

        p.end()

    def _paint_grid(self, p, w, h, dark, ph, alpha_boost=False):
        grid_col = QColor("#ffffff" if dark else "#000000")
        base_a = (12 if dark else 16) if alpha_boost else (8 if dark else 10)
        grid_col.setAlpha(base_a)
        p.setPen(QPen(grid_col, 1))
        step = 64
        offset = int((ph * 12) % step)
        for x in range(-step + offset, w + step, step):
            p.drawLine(x, 0, x, h)
        for y in range(-step + offset, h + step, step):
            p.drawLine(0, y, w, y)

    def _paint_waves(self, p, w, h, cols, dark, ph, count=3):
        for idx in range(count):
            color = QColor(cols[idx % len(cols)])
            color.setAlpha(42 if dark else 50)
            p.setPen(QPen(color, 1.6))
            pts = []
            base_y = h * (0.24 + idx * 0.24)
            amp = 22 + idx * 12
            freq = 0.0055 + idx * 0.0014
            shift = ph * (0.65 + idx * 0.25)
            for x in range(0, w + 40, 40):
                y = base_y + math.sin(x * freq + shift) * amp + math.cos(x * freq * 0.5 - shift) * 12
                pts.append(QPointF(x, y))
            for i in range(len(pts) - 1):
                p.drawLine(pts[i], pts[i + 1])

    def _paint_orbs_simple(self, p, w, h, cols, dark, alpha_boost=False):
        target = 6
        while len(self._orbs) < target:
            self._orbs.append(self._new_orb(w, h, True))
        if len(self._orbs) > target:
            self._orbs = self._orbs[:target]
        p.setPen(Qt.NoPen)
        for orb in self._orbs:
            col = QColor(cols[orb["color"] % len(cols)])
            mult = 1.25 if alpha_boost else (1.1 if dark else 0.8)
            col.setAlpha(int(orb["alpha"] * mult))
            grad = QRadialGradient(QPointF(orb["x"], orb["y"]), orb["r"])
            grad.setColorAt(0.0, col)
            trans = QColor(col)
            trans.setAlpha(0)
            grad.setColorAt(1.0, trans)
            p.setBrush(grad)
            p.drawEllipse(QPointF(orb["x"], orb["y"]), orb["r"], orb["r"])

    def _paint_particles_simple(self, p, cols, dark, twinkle=False):
        p.setPen(Qt.NoPen)
        for pt in self._particles:
            col = QColor(cols[pt["color"] % len(cols)])
            if twinkle:
                a = int(pt["alpha"] * (0.55 + 0.45 * math.sin(self._phase * 2.2 + pt["phase"])))
            else:
                a = int(pt["alpha"])
            col.setAlpha(max(20, min(255, a)))
            p.setBrush(col)
            p.drawEllipse(QPointF(pt["x"], pt["y"]), pt["r"], pt["r"])

    def _paint_links(self, p, cols, dark, dist_max=150):
        n = len(self._particles)
        for i in range(n):
            a = self._particles[i]
            for j in range(i + 1, n):
                b = self._particles[j]
                dx = a["x"] - b["x"]
                dy = a["y"] - b["y"]
                d2 = dx * dx + dy * dy
                if d2 < dist_max * dist_max:
                    dist = math.sqrt(d2)
                    alpha = int((1.0 - dist / dist_max) * (48 if dark else 62))
                    if alpha > 4:
                        col = QColor(cols[a["color"] % len(cols)])
                        col.setAlpha(alpha)
                        p.setPen(QPen(col, 1.0))
                        p.drawLine(QPointF(a["x"], a["y"]), QPointF(b["x"], b["y"]))

    def _paint_aurora(self, p, w, h, cols, dark, ph):
        for idx in range(3):
            col_hex = cols[idx % len(cols)]
            color = QColor(col_hex)
            color.setAlpha(28 if dark else 36)
            p.setPen(QPen(color, 2.0))
            pts = []
            base_y = h * (0.25 + idx * 0.22)
            shift = ph * (0.5 + idx * 0.22)
            for x in range(0, w + 32, 32):
                y = base_y + math.sin(x * 0.004 + shift) * 45 + math.sin(x * 0.009 - shift) * 18
                pts.append(QPointF(x, y))
            for i in range(len(pts) - 1):
                p.drawLine(pts[i], pts[i + 1])