import tempfile
import threading
from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
)

from core.updater import download_file, run_installer


class UpdateDialog(QDialog):
    progress_signal = Signal(int, str)
    error_signal = Signal(str)
    install_finished = Signal()

    def __init__(self, update_info: dict, parent=None):
        super().__init__(parent)
        self.update_info = update_info

        self.setWindowTitle("Доступно обновление")
        self.setModal(True)
        self.setMinimumWidth(440)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 16)
        layout.setSpacing(12)

        title = QLabel(f"Вышло обновление {update_info['version']}")
        title.setStyleSheet("font-size: 16px; font-weight: 700;")
        layout.addWidget(title)

        notes = update_info.get("notes") or "Список изменений не указан."
        notes_label = QLabel(notes)
        notes_label.setWordWrap(True)
        notes_label.setObjectName("Muted")
        layout.addWidget(notes_label)

        self.progress = QProgressBar()
        self.progress.setVisible(False)
        self.progress.setTextVisible(True)
        self.progress.setRange(0, 100)
        layout.addWidget(self.progress)

        self.status_label = QLabel("")
        self.status_label.setObjectName("Muted")
        self.status_label.setVisible(False)
        layout.addWidget(self.status_label)

        btn_row = QHBoxLayout()
        btn_row.addStretch()

        self.later_btn = QPushButton("Позже")
        self.later_btn.clicked.connect(self.reject)

        self.update_btn = QPushButton("Обновить")
        self.update_btn.setObjectName("Green")
        self.update_btn.clicked.connect(self._start_update)

        btn_row.addWidget(self.later_btn)
        btn_row.addWidget(self.update_btn)
        layout.addLayout(btn_row)

        self.progress_signal.connect(self._on_progress)
        self.error_signal.connect(self._on_error)

    def _on_progress(self, percent: int, text: str):
        self.progress.setValue(percent)
        if text:
            self.status_label.setText(text)

    def _on_error(self, text: str):
        self.status_label.setText(f"Ошибка: {text}")
        self.update_btn.setEnabled(True)
        self.later_btn.setEnabled(True)
        self.progress.setVisible(False)

    def _start_update(self):
        self.update_btn.setEnabled(False)
        self.later_btn.setEnabled(False)
        self.progress.setVisible(True)
        self.status_label.setVisible(True)
        self.status_label.setText("Скачивание...")
        self.progress.setValue(0)

        def worker():
            try:
                tmp_dir = Path(tempfile.gettempdir()) / "OpenAppsUpdate"
                installer_path = tmp_dir / "OpenAppsSetup.exe"

                def on_progress(downloaded, total):
                    if total > 0:
                        percent = int(downloaded * 100 / total)
                        self.progress_signal.emit(percent, "")
                    else:
                        mb = downloaded / (1024 * 1024)
                        self.progress_signal.emit(0, f"Скачано: {mb:.1f} МБ")

                download_file(self.update_info["url"], installer_path, on_progress)
                self.progress_signal.emit(100, "Запуск установщика...")
                run_installer(installer_path)
                self.install_finished.emit()
            except Exception as e:
                self.error_signal.emit(str(e))

        threading.Thread(target=worker, daemon=True).start()