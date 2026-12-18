import uuid
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from core.config import save_config
from core.icon_utils import get_file_icon
from core.processes import clean_path


class AddTab(QWidget):
    apps_changed = Signal()
    notify = Signal(str)

    def __init__(self, config: dict, parent=None):
        super().__init__(parent)
        self.config = config
        self.editing_id = None

        self.setObjectName("Page")
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(10)

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Название кнопки (например: Telegram, zapret)")

        path_row = QHBoxLayout()
        self.path_input = QLineEdit()
        self.path_input.setPlaceholderText("Путь к .exe, .bat или .lnk")
        browse_btn = QPushButton("Обзор...")
        browse_btn.clicked.connect(self._browse)
        path_row.addWidget(self.path_input, 1)
        path_row.addWidget(browse_btn)

        self.proc_input = QLineEdit()
        self.proc_input.setPlaceholderText("Имя процесса (например: Telegram.exe или winws2.exe)")

        root.addWidget(QLabel("Название:"))
        root.addWidget(self.name_input)
        root.addWidget(QLabel("Путь:"))
        root.addLayout(path_row)
        root.addWidget(QLabel("Имя процесса:"))
        root.addWidget(self.proc_input)

        btn_row = QHBoxLayout()
        self.save_btn = QPushButton("Добавить")
        self.save_btn.setObjectName("Green")
        self.save_btn.clicked.connect(self._save_app)

        self.cancel_btn = QPushButton("Отмена")
        self.cancel_btn.clicked.connect(self._reset_form)
        self.cancel_btn.hide()

        btn_row.addWidget(self.save_btn)
        btn_row.addWidget(self.cancel_btn)
        btn_row.addStretch()
        root.addLayout(btn_row)

        root.addWidget(QLabel("Добавленные приложения:"))

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list_widget = QWidget()
        self.list_layout = QVBoxLayout(self.list_widget)
        self.list_layout.setContentsMargins(0, 0, 0, 0)
        self.list_layout.setSpacing(8)
        self.list_layout.addStretch()
        scroll.setWidget(self.list_widget)
        root.addWidget(scroll, 1)

        self.reload_list()

    def _browse(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Выберите приложение или батник",
            "",
            "Программы (*.exe *.bat *.cmd *.lnk);;Все файлы (*.*)",
        )
        if not file_path:
            return

        file_path = clean_path(file_path)
        self.path_input.setText(file_path)

        p = Path(file_path)
        if not self.name_input.text().strip():
            self.name_input.setText(p.stem)
        if p.suffix.lower() == ".exe" and not self.proc_input.text().strip():
            self.proc_input.setText(p.name)

    def _save_app(self):
        name = self.name_input.text().strip()
        path = clean_path(self.path_input.text())
        proc = self.proc_input.text().strip()

        if not name or not path:
            self.notify.emit("Заполните название и путь")
            return

        p = Path(path)
        if not proc and p.suffix.lower() == ".exe":
            proc = p.name

        if not proc:
            self.notify.emit("Укажите имя процесса (например: winws2.exe)")
            return

        apps = self.config.setdefault("apps", [])

        if self.editing_id:
            for a in apps:
                if a["id"] == self.editing_id:
                    a["name"] = name
                    a["path"] = path
                    a["process"] = proc
                    break
            self.notify.emit(f"{name} обновлён")
        else:
            apps.append({
                "id": uuid.uuid4().hex[:8],
                "name": name,
                "path": path,
                "process": proc,
            })
            self.notify.emit(f"{name} добавлен")

        save_config(self.config)
        self._reset_form()
        self.reload_list()
        self.apps_changed.emit()

    def _reset_form(self):
        self.editing_id = None
        self.name_input.clear()
        self.path_input.clear()
        self.proc_input.clear()
        self.save_btn.setText("Добавить")
        self.cancel_btn.hide()

    def _edit_app(self, app: dict):
        self.editing_id = app["id"]
        self.name_input.setText(app["name"])
        self.path_input.setText(app["path"])
        self.proc_input.setText(app.get("process", ""))
        self.save_btn.setText("Сохранить")
        self.cancel_btn.show()

    def _delete_app(self, app_id: str):
        apps = self.config.get("apps", [])
        self.config["apps"] = [a for a in apps if a["id"] != app_id]
        save_config(self.config)
        self.reload_list()
        self.apps_changed.emit()
        self.notify.emit("Приложение удалено")

    def reload_list(self):
        while self.list_layout.count():
            item = self.list_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        for app in self.config.get("apps", []):
            row = QFrame()
            row.setObjectName("Card")
            h = QHBoxLayout(row)
            h.setContentsMargins(12, 8, 12, 8)
            h.setSpacing(10)

            icon_label = QLabel()
            icon_label.setFixedSize(28, 28)
            icon_label.setAlignment(Qt.AlignCenter)
            icon = get_file_icon(app.get("path", ""), 24)
            icon_label.setPixmap(icon.pixmap(24, 24))
            h.addWidget(icon_label)

            text_col = QVBoxLayout()
            text_col.setSpacing(2)
            title = QLabel(app["name"])
            title.setStyleSheet("font-weight: 700;")
            sub = QLabel(f"{app['path']}\nПроцесс: {app.get('process', '')}")
            sub.setObjectName("Muted")
            sub.setWordWrap(True)
            text_col.addWidget(title)
            text_col.addWidget(sub)
            h.addLayout(text_col, 1)

            edit_btn = QPushButton("Изменить")
            edit_btn.clicked.connect(lambda _, a=app: self._edit_app(a))
            del_btn = QPushButton("Удалить")
            del_btn.setObjectName("Danger")
            del_btn.clicked.connect(lambda _, aid=app["id"]: self._delete_app(aid))

            h.addWidget(edit_btn)
            h.addWidget(del_btn)
            self.list_layout.addWidget(row)

        self.list_layout.addStretch()