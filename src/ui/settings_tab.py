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
from core.version import __version__


class SettingsTab(QWidget):
    theme_changed = Signal(str)
    monitor_changed = Signal(bool)
    bg_animation_changed = Signal(bool)
    notify = Signal(str)
    autostart_changed = Signal(bool)
    check_updates_requested = Signal()

    def __init__(self, config: dict, parent=None):
        super().__init__(parent)
        self.config = config

        self.setObjectName("Page")
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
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

        self.bg_anim_cb = QCheckBox("Анимированный фон (лайм/жёлтые частицы)")
        self.bg_anim_cb.setChecked(config.get("bg_animation", True))
        self.bg_anim_cb.toggled.connect(self._on_bg_animation)
        root.addWidget(self.bg_anim_cb)

        self.autostart_cb = QCheckBox("Автозапуск с Windows (через Планировщик, без UAC)")
        self.autostart_cb.setChecked(is_autostart_enabled())
        self.autostart_cb.toggled.connect(self._on_autostart)
        root.addWidget(self.autostart_cb)

        self.check_updates_cb = QCheckBox("Проверять обновления при запуске")
        self.check_updates_cb.setChecked(config.get("check_updates_on_start", True))
        self.check_updates_cb.toggled.connect(self._on_check_updates)
        root.addWidget(self.check_updates_cb)

        buttons_row = QHBoxLayout()
        open_dir_btn = QPushButton("Открыть папку конфига")
        open_dir_btn.clicked.connect(self._open_config_dir)

        update_btn = QPushButton("Проверить обновления")
        update_btn.clicked.connect(self.check_updates_requested.emit)

        reset_btn = QPushButton("Сбросить настройки")
        reset_btn.setObjectName("Danger")
        reset_btn.clicked.connect(self._reset_settings)

        buttons_row.addWidget(open_dir_btn)
        buttons_row.addWidget(update_btn)
        buttons_row.addWidget(reset_btn)
        buttons_row.addStretch()
        root.addLayout(buttons_row)

        is_admin = bool(ctypes.windll.shell32.IsUserAnAdmin())
        info = QLabel(
            f"Версия: {__version__}\n"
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

    def _on_bg_animation(self, checked: bool):
        self.config["bg_animation"] = checked
        save_config(self.config)
        self.bg_animation_changed.emit(checked)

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

    def _on_check_updates(self, checked: bool):
        self.config["check_updates_on_start"] = checked
        save_config(self.config)

    def _open_config_dir(self):
        APP_DIR.mkdir(parents=True, exist_ok=True)
        os.startfile(str(APP_DIR))

    def _reset_settings(self):
        self.config["theme"] = DEFAULT_CONFIG["theme"]
        self.config["notifications"] = DEFAULT_CONFIG["notifications"]
        self.config["show_monitor"] = DEFAULT_CONFIG["show_monitor"]
        self.config["bg_animation"] = DEFAULT_CONFIG["bg_animation"]
        self.config["check_updates_on_start"] = DEFAULT_CONFIG["check_updates_on_start"]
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

        self.bg_anim_cb.blockSignals(True)
        self.bg_anim_cb.setChecked(self.config["bg_animation"])
        self.bg_anim_cb.blockSignals(False)

        self.check_updates_cb.blockSignals(True)
        self.check_updates_cb.setChecked(self.config["check_updates_on_start"])
        self.check_updates_cb.blockSignals(False)

        self.theme_changed.emit(self.config["theme"])
        self.monitor_changed.emit(self.config["show_monitor"])
        self.bg_animation_changed.emit(self.config["bg_animation"])
        self.notify.emit("Настройки сброшены")