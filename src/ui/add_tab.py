import threading
import uuid
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, Signal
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

from core.app_scanner import scan_installed_apps
from core.config import save_config
from core.icon_utils import get_file_icon
from core.logger import log_event
from core.processes import clean_path


class AddTab(QWidget):
    apps_changed = Signal()
    notify = Signal(str)
    scan_done = Signal(list)

    def __init__(self, config: dict, parent=None):
        super().__init__(parent)
        self.config = config
        self.editing_id = None
        self._scanned_apps: list[dict] = []
        self._scan_started = False
        self._scanning = False

        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(220)
        self._search_timer.timeout.connect(self._render_pc_results)

        self.setObjectName("Page")
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(8)

        root.addWidget(QLabel("Найти приложение на ПК:"))
        pc_row = QHBoxLayout()
        self.pc_search_input = QLineEdit()
        self.pc_search_input.setPlaceholderText("Начни вводить название: Telegram, Steam, Chrome...")
        self.pc_search_input.textChanged.connect(self._on_pc_search_changed)
        pc_row.addWidget(self.pc_search_input, 1)

        self.scan_btn = QPushButton("Обновить список")
        self.scan_btn.clicked.connect(self._start_scan)
        pc_row.addWidget(self.scan_btn)
        root.addLayout(pc_row)

        self.scan_status = QLabel("")
        self.scan_status.setObjectName("Muted")
        self.scan_status.hide()
        root.addWidget(self.scan_status)

        self.results_scroll = QScrollArea()
        self.results_scroll.setWidgetResizable(True)
        self.results_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.results_scroll.setFixedHeight(190)
        self.results_widget = QWidget()
        self.results_layout = QVBoxLayout(self.results_widget)
        self.results_layout.setContentsMargins(0, 0, 0, 0)
        self.results_layout.setSpacing(6)
        self.results_layout.addStretch()
        self.results_scroll.setWidget(self.results_widget)
        self.results_scroll.hide()
        root.addWidget(self.results_scroll)

        root.addWidget(QLabel("Или добавьте вручную:"))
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

        self.args_input = QLineEdit()
        self.args_input.setPlaceholderText("Аргументы запуска (необязательно, например: --silent)")

        self.depends_input = QLineEdit()
        self.depends_input.setPlaceholderText("Ждать процесс перед запуском (необязательно, например: steam.exe)")

        self.hotkey_input = QLineEdit()
        self.hotkey_input.setPlaceholderText("Горячая клавиша (необязательно, например: F1 или Ctrl+Alt+T)")

        root.addWidget(QLabel("Название:"))
        root.addWidget(self.name_input)
        root.addWidget(QLabel("Путь:"))
        root.addLayout(path_row)
        root.addWidget(QLabel("Имя процесса:"))
        root.addWidget(self.proc_input)

        opt_row = QHBoxLayout()
        opt_col1 = QVBoxLayout()
        opt_col1.addWidget(QLabel("Аргументы:"))
        opt_col1.addWidget(self.args_input)
        opt_col2 = QVBoxLayout()
        opt_col2.addWidget(QLabel("Ждать процесс:"))
        opt_col2.addWidget(self.depends_input)
        opt_col3 = QVBoxLayout()
        opt_col3.addWidget(QLabel("Горячая клавиша:"))
        opt_col3.addWidget(self.hotkey_input)
        opt_row.addLayout(opt_col1, 1)
        opt_row.addLayout(opt_col2, 1)
        opt_row.addLayout(opt_col3, 1)
        root.addLayout(opt_row)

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

        self.scan_done.connect(self._on_scan_done)
        self.reload_list()

    def showEvent(self, event):
        super().showEvent(event)
        if not self._scan_started and not self._scanning:
            self._start_scan()

    def _start_scan(self):
        if self._scanning:
            return
        self._scanning = True
        self._scan_started = True
        self.scan_btn.setEnabled(False)
        self.scan_status.setText("Сканирую установленные программы на ПК...")
        self.scan_status.show()

        def worker():
            try:
                apps = scan_installed_apps()
            except Exception:
                apps = []
            self.scan_done.emit(apps)

        threading.Thread(target=worker, daemon=True).start()

    def _on_scan_done(self, apps: list):
        self._scanning = False
        self.scan_btn.setEnabled(True)
        self._scanned_apps = apps
        self.scan_status.setText(f"Найдено программ: {len(apps)}")
        self._render_pc_results()

    def _on_pc_search_changed(self):
        self._search_timer.start()

    def _render_pc_results(self):
        query = (self.pc_search_input.text() or "").strip().lower()

        if not query:
            self._clear_results_layout()
            self.results_scroll.hide()
            return

        scored = []
        for app in self._scanned_apps:
            name = (app.get("name") or "").lower()
            path = (app.get("path") or "").lower()

            score = 0
            if name.startswith(query):
                score = 100
            elif f" {query}" in name:
                score = 85
            elif query in name:
                score = 70
            elif query in path:
                score = 15

            if score > 0:
                scored.append((score, app))

        if not scored:
            self._clear_results_layout()
            self.results_scroll.hide()
            return

        scored.sort(key=lambda x: (-x[0], x[1]["name"].lower()))
        matched = [a for _, a in scored[:10]]

        self._clear_results_layout()
        self.results_scroll.show()

        existing_paths = {
            clean_path(a.get("path", "")).lower()
            for a in self.config.get("apps", [])
        }

        for app in matched:
            row = QFrame()
            row.setObjectName("Card")
            h = QHBoxLayout(row)
            h.setContentsMargins(10, 6, 10, 6)
            h.setSpacing(10)

            icon_label = QLabel()
            icon_label.setFixedSize(24, 24)
            icon_label.setAlignment(Qt.AlignCenter)
            icon = get_file_icon(app["path"], 20)
            icon_label.setPixmap(icon.pixmap(20, 20))
            h.addWidget(icon_label)

            text_col = QVBoxLayout()
            text_col.setSpacing(1)
            title = QLabel(app["name"])
            title.setStyleSheet("font-weight: 700;")
            sub = QLabel(app["path"])
            sub.setObjectName("Muted")
            sub.setWordWrap(False)
            text_col.addWidget(title)
            text_col.addWidget(sub)
            h.addLayout(text_col, 1)

            already = app["path"].lower() in existing_paths
            add_btn = QPushButton("Добавлено" if already else "Добавить")
            add_btn.setEnabled(not already)
            if not already:
                add_btn.setObjectName("Green")
                add_btn.clicked.connect(lambda _, a=app: self._quick_add(a))
            h.addWidget(add_btn)

            self.results_layout.addWidget(row)

        self.results_layout.addStretch()

    def _clear_results_layout(self):
        while self.results_layout.count():
            item = self.results_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

    def _quick_add(self, app: dict):
        apps = self.config.setdefault("apps", [])
        path = clean_path(app["path"])
        for a in apps:
            if clean_path(a.get("path", "")).lower() == path.lower():
                self.notify.emit("Это приложение уже добавлено")
                return

        proc = app.get("process") or Path(path).name
        name = app.get("name") or Path(path).stem

        apps.append({
            "id": uuid.uuid4().hex[:8],
            "name": name,
            "path": path,
            "process": proc,
            "args": "",
            "depends_on": "",
            "hotkey": "",
        })
        save_config(self.config)
        log_event(f"Добавлено приложение: {name} ({path})")
        self.reload_list()
        self.apps_changed.emit()
        self.notify.emit(f"{name} добавлен")
        self._render_pc_results()

    def edit_app_by_id(self, app_id: str):
        app = next((a for a in self.config.get("apps", []) if a["id"] == app_id), None)
        if app:
            self._edit_app(app)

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
        args = self.args_input.text().strip()
        depends = self.depends_input.text().strip()
        hotkey = self.hotkey_input.text().strip()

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
                    a["args"] = args
                    a["depends_on"] = depends
                    a["hotkey"] = hotkey
                    break
            log_event(f"Обновлено приложение: {name}")
            self.notify.emit(f"{name} обновлён")
        else:
            apps.append({
                "id": uuid.uuid4().hex[:8],
                "name": name,
                "path": path,
                "process": proc,
                "args": args,
                "depends_on": depends,
                "hotkey": hotkey,
            })
            log_event(f"Добавлено приложение: {name} ({path})")
            self.notify.emit(f"{name} добавлен")

        save_config(self.config)
        self._reset_form()
        self.reload_list()
        self.apps_changed.emit()
        self._render_pc_results()

    def _reset_form(self):
        self.editing_id = None
        self.name_input.clear()
        self.path_input.clear()
        self.proc_input.clear()
        self.args_input.clear()
        self.depends_input.clear()
        self.hotkey_input.clear()
        self.save_btn.setText("Добавить")
        self.cancel_btn.hide()

    def _edit_app(self, app: dict):
        self.editing_id = app["id"]
        self.name_input.setText(app["name"])
        self.path_input.setText(app["path"])
        self.proc_input.setText(app.get("process", ""))
        self.args_input.setText(app.get("args", ""))
        self.depends_input.setText(app.get("depends_on", ""))
        self.hotkey_input.setText(app.get("hotkey", ""))
        self.save_btn.setText("Сохранить")
        self.cancel_btn.show()

    def _delete_app(self, app_id: str):
        apps = self.config.get("apps", [])
        app = next((a for a in apps if a["id"] == app_id), None)
        self.config["apps"] = [a for a in apps if a["id"] != app_id]
        save_config(self.config)
        if app:
            log_event(f"Удалено приложение: {app['name']}")
        self.reload_list()
        self.apps_changed.emit()
        self.notify.emit("Приложение удалено")
        self._render_pc_results()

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
            details = f"{app['path']}  •  {app.get('process', '')}"
            extra = []
            if app.get("args"):
                extra.append(f"args: {app['args']}")
            if app.get("depends_on"):
                extra.append(f"ждёт: {app['depends_on']}")
            if app.get("hotkey"):
                extra.append(f"клавиша: {app['hotkey']}")
            if extra:
                details += "\n" + "  •  ".join(extra)
            sub = QLabel(details)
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