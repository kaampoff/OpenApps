from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QWidget

from core.theme import THEMES


class TitleButton(QPushButton):
    def __init__(self, kind: str, parent=None):
        super().__init__(parent)
        self.kind = kind
        self._theme = THEMES["dark"]
        self._hovered = False

        self.setFixedSize(42, 32)
        self.setFlat(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setStyleSheet("QPushButton { background: transparent; border: none; padding: 0px; }")

    def set_theme(self, theme: dict):
        self._theme = theme
        self.update()

    def enterEvent(self, event):
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        t = self._theme
        is_close = self.kind == "close"

        if is_close and self._hovered:
            bg = QColor("#e81123")
        elif self._hovered:
            bg = QColor(t.get("card_hover", "#202a32"))
        else:
            bg = None

        if bg is not None:
            p.setPen(Qt.NoPen)
            p.setBrush(bg)
            p.drawRoundedRect(QRectF(2, 2, self.width() - 4, self.height() - 4), 6, 6)

        if is_close and self._hovered:
            col = QColor("#ffffff")
        else:
            col = QColor(t.get("muted", "#8a96a0"))

        pen = QPen(col, 1.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)

        cx = self.width() / 2.0
        cy = self.height() / 2.0

        if self.kind == "min":
            p.drawLine(QPointF(cx - 5, cy), QPointF(cx + 5, cy))

        elif self.kind == "max":
            p.drawRect(QRectF(cx - 4.5, cy - 4.5, 9, 9))

        elif self.kind == "restore":
            p.drawRect(QRectF(cx - 4, cy - 3, 8, 8))
            p.drawLine(QPointF(cx - 1.5, cy - 5), QPointF(cx + 5, cy - 5))
            p.drawLine(QPointF(cx + 5, cy - 5), QPointF(cx + 5, cy + 1.5))

        elif self.kind == "close":
            p.drawLine(QPointF(cx - 5, cy - 5), QPointF(cx + 5, cy + 5))
            p.drawLine(QPointF(cx + 5, cy - 5), QPointF(cx - 5, cy + 5))

        p.end()


class TitleBar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._theme = THEMES["dark"]
        self.setFixedHeight(34)
        self.setAttribute(Qt.WA_TranslucentBackground, True)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 0, 0, 0)
        layout.setSpacing(0)

        self.title_label = QLabel("OpenApps")
        self.title_label.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.title_label.setStyleSheet(
            "font-size: 12px; font-weight: 700; background: transparent;"
        )
        layout.addWidget(self.title_label)
        layout.addStretch()

        self.btn_min = TitleButton("min")
        self.btn_max = TitleButton("max")
        self.btn_close = TitleButton("close")

        self.btn_min.clicked.connect(lambda: self.window().showMinimized())
        self.btn_max.clicked.connect(self._toggle_max)
        self.btn_close.clicked.connect(lambda: self.window().close())

        layout.addWidget(self.btn_min)
        layout.addWidget(self.btn_max)
        layout.addWidget(self.btn_close)

    def set_theme(self, theme: dict):
        self._theme = theme
        muted = theme.get("muted", "#8a96a0")
        self.title_label.setStyleSheet(
            f"font-size: 12px; font-weight: 700; color: {muted}; background: transparent;"
        )
        self.btn_min.set_theme(theme)
        self.btn_max.set_theme(theme)
        self.btn_close.set_theme(theme)

    def set_maximized(self, maximized: bool):
        self.btn_max.kind = "restore" if maximized else "max"
        self.btn_max.update()

    def _toggle_max(self):
        win = self.window()
        if win.isMaximized():
            win.showNormal()
        else:
            win.showMaximized()
        self.set_maximized(win.isMaximized())

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            win = self.window()
            if win.isMaximized():
                gpos = event.globalPosition().toPoint()
                ratio = gpos.x() / max(1, win.width())
                local_y = event.position().toPoint().y()
                win.showNormal()
                new_x = gpos.x() - int(win.width() * ratio)
                win.move(new_x, gpos.y() - local_y)
            wh = win.windowHandle()
            if wh is not None:
                wh.startSystemMove()
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._toggle_max()
            event.accept()
        else:
            super().mouseDoubleClickEvent(event)