import uuid

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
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
from core.logger import log_event


class ScenariosTab(QWidget):
    notify = Signal(str)
    scenarios_changed = Signal()
    run_scenario_requested = Signal(str)

    def __init__(self, config: dict, parent=None):
        super().__init__(parent)
        self.config = config
        self.editing_id = None
        self.app_combos: dict[str, QComboBox] = {}

        self.setObjectName("Page")
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(10)

        root.addWidget(QLabel("Название сценария:"))
        name_row = QHBoxLayout()
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Например: Игровой режим, Работа, Стрим")
        name_row.addWidget(self.name_input, 1)

        self.save_btn = QPushButton("Создать сценарий")
        self.save_btn.setObjectName("Green")
        self.save_btn.clicked.connect(self._save_scenario)
        name_row.addWidget(self.save_btn)

        self.cancel_btn = QPushButton("Отмена")
        self.cancel_btn.clicked.connect(self._reset_form)
        self.cancel_btn.hide()
        name_row.addWidget(self.cancel_btn)
        root.addLayout(name_row)

        root.addWidget(QLabel("Что делать с приложениями при запуске сценария:"))
        apps_scroll = QScrollArea()
        apps_scroll.setWidgetResizable(True)
        apps_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        apps_scroll.setFixedHeight(220)

        self.apps_widget = QWidget()
        self.apps_layout = QVBoxLayout(self.apps_widget)
        self.apps_layout.setContentsMargins(0, 0, 0, 0)
        self.apps_layout.setSpacing(6)
        self.apps_layout.addStretch()
        apps_scroll.setWidget(self.apps_widget)
        root.addWidget(apps_scroll)

        root.addWidget(QLabel("Мои сценарии:"))
        sc_scroll = QScrollArea()
        sc_scroll.setWidgetResizable(True)
        sc_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list_widget = QWidget()
        self.list_layout = QVBoxLayout(self.list_widget)
        self.list_layout.setContentsMargins(0, 0, 0, 0)
        self.list_layout.setSpacing(8)
        self.list_layout.addStretch()
        sc_scroll.setWidget(self.list_widget)
        root.addWidget(sc_scroll, 1)

        self.reload_all()

    def reload_all(self):
        self._rebuild_apps_editor()
        self._rebuild_scenarios_list()

    def _rebuild_apps_editor(self):
        while self.apps_layout.count():
            item = self.apps_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
        self.app_combos.clear()

        apps = self.config.get("apps", [])
        if not apps:
            lbl = QLabel("Пока нет добавленных приложений на главной.")
            lbl.setObjectName("Muted")
            self.apps_layout.addWidget(lbl)
            self.apps_layout.addStretch()
            return

        for app in apps:
            row = QFrame()
            row.setObjectName("Card")
            h = QHBoxLayout(row)
            h.setContentsMargins(10, 6, 10, 6)
            h.setSpacing(10)

            icon_label = QLabel()
            icon_label.setFixedSize(24, 24)
            icon_label.setAlignment(Qt.AlignCenter)
            icon = get_file_icon(app.get("path", ""), 20)
            icon_label.setPixmap(icon.pixmap(20, 20))
            h.addWidget(icon_label)

            name_label = QLabel(app.get("name", ""))
            name_label.setStyleSheet("font-weight: 700;")
            h.addWidget(name_label, 1)

            combo = QComboBox()
            combo.addItem("Не участвует", "none")
            combo.addItem("Включить", "on")
            combo.addItem("Выключить", "off")
            combo.setFixedWidth(160)
            h.addWidget(combo)

            self.app_combos[app["id"]] = combo
            self.apps_layout.addWidget(row)

        self.apps_layout.addStretch()

    def _rebuild_scenarios_list(self):
        while self.list_layout.count():
            item = self.list_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        scenarios = self.config.get("scenarios", [])
        apps_by_id = {a["id"]: a for a in self.config.get("apps", [])}

        if not scenarios:
            lbl = QLabel("Сценариев пока нет. Создайте первый выше.")
            lbl.setObjectName("Muted")
            self.list_layout.addWidget(lbl)
            self.list_layout.addStretch()
            return

        for sc in scenarios:
            row = QFrame()
            row.setObjectName("Card")
            h = QHBoxLayout(row)
            h.setContentsMargins(12, 8, 12, 8)
            h.setSpacing(10)

            text_col = QVBoxLayout()
            text_col.setSpacing(2)
            title = QLabel(sc.get("name", "Сценарий"))
            title.setStyleSheet("font-weight: 700; font-size: 14px;")

            parts_on = []
            parts_off = []
            for it in sc.get("items", []):
                app = apps_by_id.get(it.get("app_id"))
                if not app:
                    continue
                if it.get("state") == "on":
                    parts_on.append(app.get("name", ""))
                elif it.get("state") == "off":
                    parts_off.append(app.get("name", ""))

            desc_parts = []
            if parts_on:
                desc_parts.append("Включить: " + ", ".join(parts_on))
            if parts_off:
                desc_parts.append("Выключить: " + ", ".join(parts_off))
            desc = "  •  ".join(desc_parts) if desc_parts else "Пустой сценарий"

            sub = QLabel(desc)
            sub.setObjectName("Muted")
            sub.setWordWrap(True)
            text_col.addWidget(title)
            text_col.addWidget(sub)
            h.addLayout(text_col, 1)

            run_btn = QPushButton("▶ Запустить")
            run_btn.setObjectName("Green")
            run_btn.clicked.connect(lambda _, sid=sc["id"]: self.run_scenario_requested.emit(sid))
            h.addWidget(run_btn)

            edit_btn = QPushButton("Изменить")
            edit_btn.clicked.connect(lambda _, s=sc: self._edit_scenario(s))
            h.addWidget(edit_btn)

            del_btn = QPushButton("Удалить")
            del_btn.setObjectName("Danger")
            del_btn.clicked.connect(lambda _, sid=sc["id"]: self._delete_scenario(sid))
            h.addWidget(del_btn)

            self.list_layout.addWidget(row)

        self.list_layout.addStretch()

    def _save_scenario(self):
        name = self.name_input.text().strip()
        if not name:
            self.notify.emit("Введите название сценария")
            return

        items = []
        for app_id, combo in self.app_combos.items():
            state = combo.currentData()
            if state in ("on", "off"):
                items.append({"app_id": app_id, "state": state})

        if not items:
            self.notify.emit("Выберите хотя бы одно приложение для сценария")
            return

        scenarios = self.config.setdefault("scenarios", [])
        if self.editing_id:
            for sc in scenarios:
                if sc["id"] == self.editing_id:
                    sc["name"] = name
                    sc["items"] = items
                    break
            log_event(f"Сценарий обновлён: {name}")
            self.notify.emit(f"Сценарий «{name}» обновлён")
        else:
            scenarios.append({
                "id": uuid.uuid4().hex[:8],
                "name": name,
                "items": items,
            })
            log_event(f"Сценарий создан: {name}")
            self.notify.emit(f"Сценарий «{name}» создан")

        save_config(self.config)
        self._reset_form()
        self.reload_all()
        self.scenarios_changed.emit()

    def _reset_form(self):
        self.editing_id = None
        self.name_input.clear()
        self.save_btn.setText("Создать сценарий")
        self.cancel_btn.hide()
        for combo in self.app_combos.values():
            combo.setCurrentIndex(0)

    def _edit_scenario(self, sc: dict):
        self.editing_id = sc["id"]
        self.name_input.setText(sc.get("name", ""))
        self.save_btn.setText("Сохранить сценарий")
        self.cancel_btn.show()

        state_by_app = {it.get("app_id"): it.get("state") for it in sc.get("items", [])}
        for app_id, combo in self.app_combos.items():
            state = state_by_app.get(app_id, "none")
            idx = combo.findData(state)
            if idx >= 0:
                combo.setCurrentIndex(idx)

    def _delete_scenario(self, sc_id: str):
        scenarios = self.config.get("scenarios", [])
        target = next((s for s in scenarios if s["id"] == sc_id), None)
        self.config["scenarios"] = [s for s in scenarios if s["id"] != sc_id]
        save_config(self.config)
        if target:
            log_event(f"Сценарий удалён: {target.get('name')}")
        if self.editing_id == sc_id:
            self._reset_form()
        self.reload_all()
        self.scenarios_changed.emit()
        self.notify.emit("Сценарий удалён")