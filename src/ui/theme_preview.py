from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QConicalGradient,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import QWidget

from core.theme import THEMES, hex_to_rgb


def _rgba(hex_color: str, alpha: float) -> QColor:
    r, g, b = hex_to_rgb(hex_color)
    c = QColor(r, g, b)
    c.setAlpha(int(max(0.0, min(1.0, alpha)) * 255))
    return c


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


class ThemePreview(QWidget):
    def __init__(self, theme: dict | None = None, parent=None):
        super().__init__(parent)
        self._theme = theme or THEMES["dark"]
        self.setMinimumSize(300, 220)
        self.setMaximumHeight(260)

    def set_theme(self, theme: dict):
        self._theme = theme or THEMES["dark"]
        self.update()

    @staticmethod
    def _rounded_path(rect: QRectF, radius: float) -> QPainterPath:
        path = QPainterPath()
        path.addRoundedRect(rect, radius, radius)
        return path

    def paintEvent(self, event):
        t = self._theme
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        w = self.width()
        h = self.height()
        outer = QRectF(1, 1, w - 2, h - 2)

        bg_hex = t.get("bg", "#090c0f")
        border_hex = t.get("border", "#25313b")
        card_hex = t.get("card", "#171e24")
        card_hover_hex = t.get("card_hover", "#202a32")
        accent_hex = t.get("accent", "#c6ff00")
        btn_on_hex = t.get("btn_on", "#c6ff00")
        btn_off_hex = t.get("btn_off", "#182027")

        bg = QColor(bg_hex)
        border = QColor(border_hex)
        accent = QColor(accent_hex)
        card = QColor(card_hex)
        card_hover = QColor(card_hover_hex)

        text, muted = _best_text_colors(bg_hex)
        card_text, card_muted = _best_text_colors(card_hex)
        on_text, _ = _best_text_colors(btn_on_hex)

        p.setPen(QPen(border, 1.2))
        p.setBrush(bg)
        p.drawRoundedRect(outer, 12, 12)

        sb_w = max(66.0, w * 0.21)
        alpha = float(t.get("sidebar_alpha", 0.62 if t.get("dark_base", True) else 0.72))
        sidebar_col = _rgba(t.get("sidebar", "#10151a"), alpha)

        p.save()
        p.setClipPath(self._rounded_path(outer, 12))
        p.setPen(Qt.NoPen)
        p.setBrush(sidebar_col)
        p.drawRect(QRectF(1, 1, sb_w, h - 2))
        p.setPen(QPen(border, 1))
        p.drawLine(QPointF(sb_w, 1), QPointF(sb_w, h - 1))
        p.restore()

        sb_text, sb_muted = _best_text_colors(t.get("sidebar", "#10151a"))

        p.setPen(sb_text)
        f_brand = QFont("Segoe UI", 7)
        f_brand.setBold(True)
        p.setFont(f_brand)
        p.drawText(QRectF(8, 8, sb_w - 16, 16), Qt.AlignLeft | Qt.AlignVCenter, "OpenApps")

        badge_rect = QRectF(sb_w - 30, 9, 22, 12)
        p.setPen(Qt.NoPen)
        p.setBrush(accent)
        p.drawRoundedRect(badge_rect, 3, 3)
        p.setPen(on_text)
        f_badge = QFont("Segoe UI", 5)
        f_badge.setBold(True)
        p.setFont(f_badge)
        p.drawText(badge_rect, Qt.AlignCenter, "v1.4")

        nav_rect = QRectF(8, 28, sb_w - 16, 24)
        p.setPen(Qt.NoPen)
        p.setBrush(_rgba(accent_hex, 0.20))
        p.drawRoundedRect(nav_rect, 6, 6)

        p.setPen(QPen(sb_text, 1.6))
        p.drawLine(QPointF(sb_w / 2 - 6, 42), QPointF(sb_w / 2, 34))
        p.drawLine(QPointF(sb_w / 2, 34), QPointF(sb_w / 2 + 6, 42))
        p.drawLine(QPointF(sb_w / 2 - 4, 41), QPointF(sb_w / 2 - 4, 48))
        p.drawLine(QPointF(sb_w / 2 + 4, 41), QPointF(sb_w / 2 + 4, 48))

        p.setPen(QPen(accent, 2.0))
        p.drawLine(QPointF(sb_w - 11, 32), QPointF(sb_w - 11, 48))

        p.setPen(QPen(sb_muted, 1.6))
        p.drawLine(QPointF(sb_w / 2 - 5, 66), QPointF(sb_w / 2 + 5, 66))
        p.drawLine(QPointF(sb_w / 2, 61), QPointF(sb_w / 2, 71))

        mon_rect = QRectF(8, h - 46, sb_w - 16, 34)
        p.setPen(QPen(border, 1))
        p.setBrush(card)
        p.drawRoundedRect(mon_rect, 6, 6)

        ring_r = 9.0
        for idx, val in enumerate((0.38, 0.64)):
            cx_r = 8 + 14 + idx * 24
            cy_r = h - 29
            p.setPen(QPen(border, 2.4))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QPointF(cx_r, cy_r), ring_r, ring_r)
            p.setPen(QPen(accent, 2.4))
            p.drawArc(
                QRectF(cx_r - ring_r, cy_r - ring_r, ring_r * 2, ring_r * 2),
                90 * 16,
                -int(360 * 16 * val),
            )

        main_x = sb_w + 10
        main_w = w - main_x - 10
        dash_rect = QRectF(main_x, 10, main_w, 42)
        p.setPen(QPen(border, 1))
        p.setBrush(card)
        p.drawRoundedRect(dash_rect, 8, 8)

        p.setPen(card_text)
        f_clock = QFont("Segoe UI", 11)
        f_clock.setBold(True)
        p.setFont(f_clock)
        p.drawText(QRectF(main_x + 8, 13, 50, 18), Qt.AlignLeft | Qt.AlignVCenter, "06:58")

        p.setPen(card_muted)
        f_small = QFont("Segoe UI", 6)
        p.setFont(f_small)
        p.drawText(
            QRectF(main_x + 8, 30, 95, 14),
            Qt.AlignLeft | Qt.AlignVCenter,
            "19 декабря, суббота",
        )

        search_rect = QRectF(main_x + main_w - 92, 15, 84, 14)
        p.setPen(QPen(border, 1))
        p.setBrush(QColor(t.get("input_bg", "#12181e")))
        p.drawRoundedRect(search_rect, 4, 4)
        p.setPen(card_muted)
        p.drawText(search_rect.adjusted(4, 0, -4, 0), Qt.AlignLeft | Qt.AlignVCenter, "Поиск...")

        btn_rect = QRectF(main_x + main_w - 92, 32, 44, 14)
        p.setBrush(card_hover)
        p.setPen(QPen(accent, 1))
        p.drawRoundedRect(btn_rect, 4, 4)
        p.setPen(card_text)
        p.drawText(btn_rect, Qt.AlignCenter, "▶ Всё")

        cy_circle = 112.0
        r_circle = 27.0
        cx1 = main_x + main_w * 0.28
        cx2 = main_x + main_w * 0.68

        btn_on = QColor(btn_on_hex)
        btn_on_border = QColor(t.get("btn_on_border", btn_on_hex))
        glow = QColor(t.get("glow", btn_on_hex))

        g1 = QColor(glow)
        g1.setAlpha(95)
        g2 = QColor(glow)
        g2.setAlpha(0)
        grad_g = QRadialGradient(QPointF(cx1, cy_circle), r_circle + 14)
        grad_g.setColorAt(0.7, g1)
        grad_g.setColorAt(1.0, g2)
        p.setPen(Qt.NoPen)
        p.setBrush(grad_g)
        p.drawEllipse(QPointF(cx1, cy_circle), r_circle + 14, r_circle + 14)

        grad_c = QConicalGradient(QPointF(cx1, cy_circle), 45)
        grad_c.setColorAt(0.0, accent)
        grad_c.setColorAt(0.5, QColor(accent.red(), accent.green(), accent.blue(), 0))
        grad_c.setColorAt(1.0, accent)
        p.setPen(QPen(grad_c, 2.0))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(QPointF(cx1, cy_circle), r_circle + 3, r_circle + 3)

        grad_bg = QLinearGradient(cx1, cy_circle - r_circle, cx1, cy_circle + r_circle)
        grad_bg.setColorAt(0.0, btn_on.lighter(112))
        grad_bg.setColorAt(1.0, btn_on)
        p.setPen(QPen(btn_on_border, 2.2))
        p.setBrush(grad_bg)
        p.drawEllipse(QPointF(cx1, cy_circle), r_circle, r_circle)

        p.setPen(on_text)
        f_c = QFont("Segoe UI", 7)
        f_c.setBold(True)
        p.setFont(f_c)
        p.drawText(QRectF(cx1 - 30, cy_circle - 14, 60, 14), Qt.AlignCenter, "App")
        p.drawText(QRectF(cx1 - 30, cy_circle + 2, 60, 14), Qt.AlignCenter, "ВКЛ")

        btn_off = QColor(btn_off_hex)
        btn_off_border = QColor(t.get("btn_off_border", "#32414d"))
        off_text, off_muted = _best_text_colors(btn_off_hex)

        p.setPen(QPen(btn_off_border, 2.2))
        p.setBrush(btn_off)
        p.drawEllipse(QPointF(cx2, cy_circle), r_circle, r_circle)

        p.setPen(off_text)
        p.drawText(QRectF(cx2 - 30, cy_circle - 14, 60, 14), Qt.AlignCenter, "App 2")
        p.setPen(off_muted)
        p.drawText(QRectF(cx2 - 30, cy_circle + 2, 60, 14), Qt.AlignCenter, "ВЫКЛ")

        row_rect = QRectF(main_x, h - 40, main_w, 28)
        p.setPen(QPen(border, 1))
        p.setBrush(card)
        p.drawRoundedRect(row_rect, 6, 6)

        p.setPen(card_text)
        p.setFont(f_c)
        p.drawText(
            QRectF(main_x + 10, h - 40, 120, 28),
            Qt.AlignLeft | Qt.AlignVCenter,
            "Приложение",
        )

        toggle_rect = QRectF(main_x + main_w - 44, h - 35, 36, 18)
        p.setPen(Qt.NoPen)
        p.setBrush(btn_on)
        p.drawRoundedRect(toggle_rect, 5, 5)
        p.setPen(on_text)
        f_t = QFont("Segoe UI", 6)
        f_t.setBold(True)
        p.setFont(f_t)
        p.drawText(toggle_rect, Qt.AlignCenter, "ВКЛ")

        p.end()