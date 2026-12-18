from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QLabel


class Toast(QLabel):
    def __init__(self, parent):
        super().__init__(parent)
        self.setObjectName("Toast")
        self.hide()
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)

    def show_message(self, text: str, duration_ms: int = 2600):
        self.setText(text)
        self.adjustSize()
        self._reposition()
        self.show()
        self.raise_()
        self._timer.start(duration_ms)

    def _reposition(self):
        p = self.parentWidget()
        if not p:
            return
        self.move(p.width() - self.width() - 20, p.height() - self.height() - 48)