import ctypes
import os

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.autostart import disable_autostart, enable_autostart, is_autostart_enabled
from core.config import APP_DIR, DEFAULT_CONFIG, save_config
from core.theme import THEMES


class SettingsTab(QWidget):
    theme_changed = Signal(str)
    monitor_changed = Signal(bool)
    notify = Signal(str)
    autostart_changed = Signal(bool)

    def __init__(self, config: dict, parent=None):
        super().__init__(parent)
        self.config = config

        self.setObjectName("Page")
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        root.addWidget(QLabel("Тема оформления:"))
        self.theme_combo = QComboBox()
        for key, data in THEMES.items():
            self.theme_combo.addItem(data["name"], key)
        current = config.get("theme", "dark")
        idx = self.theme_combo.findData(current)
        if idx >= 0:
            self.theme_combo.setCurrentIndex(idx)
        self.theme_combo.currentIndexChanged.connect(self._on_theme)
        root.addWidget(self.theme_combo)

        self.notif_cb = QCheckBox("Показывать внутренние уведомления")
        self.notif_cb.setChecked(config.get("notifications", True))
        self.notif_cb.toggled.connect(self._on_notif)
        root.addWidget(self.notif_cb)

        self.monitor_cb = QCheckBox("Показывать мониторинг ресурсов внизу")
        self.monitor_cb.setChecked(config.get("show_monitor", True))
        self.monitor_cb.toggled.connect(self._on_monitor)
        root.addWidget(self.monitor_cb)

        self.autostart_cb = QCheckBox("Автозапуск с Windows (через Планировщик, без UAC)")
        self.autostart_cb.setChecked(is_autostart_enabled())
        self.autostart_cb.toggled.connect(self._on_autostart)
        root.addWidget(self.autostart_cb)

        buttons_row = QHBoxLayout()
        open_dir_btn = QPushButton("Открыть папку конфига")
        open_dir_btn.clicked.connect(self._open_config_dir)
        reset_btn = QPushButton("Сбросить настройки")
        reset_btn.setObjectName("Danger")
        reset_btn.clicked.connect(self._reset_settings)
        buttons_row.addWidget(open_dir_btn)
        buttons_row.addWidget(reset_btn)
        buttons_row.addStretch()
        root.addLayout(buttons_row)

        is_admin = bool(ctypes.windll.shell32.IsUserAnAdmin())
        info = QLabel(
            f"Версия: 1.0\n"
            f"Права администратора: {'да' if is_admin else 'нет'}\n"
            f"Конфиг: {APP_DIR / 'config.json'}"
        )
        info.setObjectName("Muted")
        root.addSpacing(10)
        root.addWidget(info)
        root.addStretch()

    def _on_theme(self):
        key = self.theme_combo.currentData()
        self.config["theme"] = key
        save_config(self.config)
        self.theme_changed.emit(key)

    def _on_notif(self, checked: bool):
        self.config["notifications"] = checked
        save_config(self.config)

    def _on_monitor(self, checked: bool):
        self.config["show_monitor"] = checked
        save_config(self.config)
        self.monitor_changed.emit(checked)

    def _on_autostart(self, checked: bool):
        if checked:
            ok, msg = enable_autostart()
        else:
            ok, msg = disable_autostart()

        if ok:
            self.config["autostart"] = checked
            save_config(self.config)
            self.autostart_changed.emit(checked)
            self.notify.emit("Автозапуск включён" if checked else "Автозапуск отключён")
        else:
            self.autostart_cb.blockSignals(True)
            self.autostart_cb.setChecked(not checked)
            self.autostart_cb.blockSignals(False)
            self.notify.emit(f"Ошибка автозапуска: {msg or 'нужны права администратора'}")

    def _open_config_dir(self):
        APP_DIR.mkdir(parents=True, exist_ok=True)
        os.startfile(str(APP_DIR))

    def _reset_settings(self):
        self.config["theme"] = DEFAULT_CONFIG["theme"]
        self.config["notifications"] = DEFAULT_CONFIG["notifications"]
        self.config["show_monitor"] = DEFAULT_CONFIG["show_monitor"]
        save_config(self.config)

        self.theme_combo.blockSignals(True)
        idx = self.theme_combo.findData(self.config["theme"])
        if idx >= 0:
            self.theme_combo.setCurrentIndex(idx)
        self.theme_combo.blockSignals(False)

        self.notif_cb.blockSignals(True)
        self.notif_cb.setChecked(self.config["notifications"])
        self.notif_cb.blockSignals(False)

        self.monitor_cb.blockSignals(True)
        self.monitor_cb.setChecked(self.config["show_monitor"])
        self.monitor_cb.blockSignals(False)

        self.theme_changed.emit(self.config["theme"])
        self.monitor_changed.emit(self.config["show_monitor"])
        self.notify.emit("Настройки сброшены")