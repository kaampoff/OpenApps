import math

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QWidget

from core.theme import THEMES, hex_to_rgb


def _rel_luminance(hex_color: str) -> float:
    r, g, b = [c / 255.0 for c in hex_to_rgb(hex_color)]

    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def _best_text_colors(bg_hex: str) -> tuple[QColor, QColor]:
    lum = _rel_luminance(bg_hex)
    c_white = 1.05 / (lum + 0.05)
    c_dark = (lum + 0.05) / 0.056
    if c_dark >= c_white:
        return QColor("#12161a"), QColor("#4a5560")
    return QColor("#f5f7fa"), QColor("#a0aab5")


class SidebarMonitor(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._theme = THEMES["dark"]
        self._cpu_target = 0.0
        self._ram_target = 0.0
        self._cpu_anim = 0.0
        self._ram_anim = 0.0
        self._ram_text = ""
        self._pulse = 0.0
        self.setFixedHeight(124)
        self.setToolTip("Загрузка процессора и оперативной памяти")

        self._anim_timer = QTimer(self)
        self._anim_timer.timeout.connect(self._animate)
        self._anim_timer.start(50)

    def set_theme(self, theme: dict):
        self._theme = theme
        self.update()

    def set_stats(self, cpu: float, ram_percent: float, ram_used_gb: float, ram_total_gb: float):
        self._cpu_target = max(0.0, min(100.0, float(cpu)))
        self._ram_target = max(0.0, min(100.0, float(ram_percent)))
        self._ram_text = f"RAM {ram_used_gb:.1f}/{ram_total_gb:.1f} ГБ"
        self.setToolTip(
            f"CPU: {self._cpu_target:.0f}%\n{self._ram_text} ({self._ram_target:.0f}%)"
        )

    def _animate(self):
        changed = False
        dc = self._cpu_target - self._cpu_anim
        dr = self._ram_target - self._ram_anim
        if abs(dc) > 0.15:
            self._cpu_anim += dc * 0.22
            changed = True
        else:
            self._cpu_anim = self._cpu_target

        if abs(dr) > 0.15:
            self._ram_anim += dr * 0.22
            changed = True
        else:
            self._ram_anim = self._ram_target

        self._pulse = (self._pulse + 0.12) % 6.28
        if changed or self.isVisible():
            self.update()

    def paintEvent(self, event):
        t = self._theme
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        w = self.width()
        h = self.height()

        card_hex = t.get("card", "#171e24")
        border_hex = t.get("border", "#25313b")
        accent_hex = t.get("accent", "#c6ff00")

        card_bg = QColor(card_hex)
        card_bg.setAlpha(190)
        border_col = QColor(border_hex)

        text_main, text_muted = _best_text_colors(card_hex)

        p.setPen(QPen(border_col, 1))
        p.setBrush(card_bg)
        p.drawRoundedRect(QRectF(0.5, 0.5, w - 1, h - 1), 10, 10)

        ring_d = 48.0
        top_y = (h - ring_d) / 2 - 12
        left_cx = w * 0.29
        right_cx = w * 0.71
        cy = top_y + ring_d / 2

        self._draw_gauge(
            p, left_cx, cy, ring_d, self._cpu_anim, "CPU",
            accent_hex, border_hex, text_main.name(), text_muted.name(),
        )
        self._draw_gauge(
            p, right_cx, cy, ring_d, self._ram_anim, "RAM",
            accent_hex, border_hex, text_main.name(), text_muted.name(),
        )

        if self._ram_text:
            p.setPen(text_muted)
            font = QFont("Segoe UI", 8)
            p.setFont(font)
            p.drawText(QRectF(4, h - 22, w - 8, 18), Qt.AlignCenter, self._ram_text)

        p.end()

    @staticmethod
    def _draw_gauge(p, cx, cy, d, percent, label, accent_hex, border_hex, text_hex, muted_hex):
        rect = QRectF(cx - d / 2, cy - d / 2, d, d)

        track_col = QColor(border_hex)
        p.setPen(QPen(track_col, 5.0, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(rect)

        if percent > 0.5:
            accent = QColor(accent_hex)
            p.setPen(QPen(accent, 5.0, Qt.SolidLine, Qt.RoundCap))
            start_angle = 90 * 16
            span_angle = -int(360 * 16 * (percent / 100.0))
            p.drawArc(rect, start_angle, span_angle)

        p.setPen(QColor(text_hex))
        f_val = QFont("Segoe UI", 10)
        f_val.setBold(True)
        p.setFont(f_val)
        p.drawText(QRectF(cx - d / 2, cy - 12, d, 20), Qt.AlignCenter, f"{int(round(percent))}%")

        p.setPen(QColor(muted_hex))
        f_lbl = QFont("Segoe UI", 8)
        f_lbl.setBold(True)
        p.setFont(f_lbl)
        p.drawText(QRectF(cx - d / 2, cy + d / 2 - 2, d, 16), Qt.AlignCenter, label)