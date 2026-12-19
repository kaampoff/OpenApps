import ctypes
import os
import uuid

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from core.autostart import disable_autostart, enable_autostart, is_autostart_enabled
from core.config import APP_DIR, save_config
from core.logger import clear_log, get_recent_events
from core.sound import play_ui_sound
from core.theme import get_all_themes, get_theme
from core.version import __version__
from ui.bg_animation import BG_ANIMATIONS
from ui.theme_dialog import CustomThemeDialog
from ui.theme_preview import ThemePreview


class SettingsTab(QWidget):
    theme_changed = Signal(str)
    monitor_changed = Signal(bool)
    bg_animation_changed = Signal(bool)
    bg_anim_type_changed = Signal(str)
    circle_size_changed = Signal(str)
    view_mode_changed = Signal(str)
    sound_volume_changed = Signal(int)
    snow_changed = Signal(bool)
    garland_changed = Signal(bool)
    notify = Signal(str)
    autostart_changed = Signal(bool)
    check_updates_requested = Signal()
    whats_new_requested = Signal()

    def __init__(self, config: dict, parent=None):
        super().__init__(parent)
        self.config = config

        self.setObjectName("Page")
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        content = QWidget()
        content.setStyleSheet("background: transparent;")
        main_lay = QVBoxLayout(content)
        main_lay.setContentsMargins(20, 16, 20, 16)
        main_lay.setSpacing(14)

        columns = QHBoxLayout()
        columns.setSpacing(24)

        # --- ЛЕВАЯ КОЛОНКА: твики и поведение ---
        left_col = QVBoxLayout()
        left_col.setSpacing(10)

        left_col.addWidget(QLabel("Вид и размер:"))
        combos_row = QHBoxLayout()
        combos_row.setSpacing(12)

        view_col = QVBoxLayout()
        view_col.setSpacing(4)
        view_col.addWidget(QLabel("Вид кнопок:"))
        self.view_combo = QComboBox()
        self.view_combo.addItem("Круги", "circles")
        self.view_combo.addItem("Список", "list")
        idx_v = self.view_combo.findData(config.get("view_mode", "circles"))
        if idx_v >= 0:
            self.view_combo.setCurrentIndex(idx_v)
        self.view_combo.currentIndexChanged.connect(self._on_view_mode)
        view_col.addWidget(self.view_combo)

        size_col = QVBoxLayout()
        size_col.setSpacing(4)
        size_col.addWidget(QLabel("Размер кругов:"))
        self.size_combo = QComboBox()
        self.size_combo.addItem("Маленькие", "small")
        self.size_combo.addItem("Средние", "medium")
        self.size_combo.addItem("Большие", "large")
        idx_s = self.size_combo.findData(config.get("circle_size", "medium"))
        if idx_s >= 0:
            self.size_combo.setCurrentIndex(idx_s)
        self.size_combo.currentIndexChanged.connect(self._on_circle_size)
        size_col.addWidget(self.size_combo)

        combos_row.addLayout(view_col, 1)
        combos_row.addLayout(size_col, 1)
        left_col.addLayout(combos_row)

        left_col.addSpacing(4)
        left_col.addWidget(QLabel("Звук:"))
        sound_row = QHBoxLayout()
        sound_row.setSpacing(8)

        self.sounds_cb = QCheckBox("Включить звуки")
        self.sounds_cb.setChecked(config.get("sounds_enabled", True))
        self.sounds_cb.toggled.connect(self._on_sounds)
        sound_row.addWidget(self.sounds_cb)

        self.vol_slider = QSlider(Qt.Horizontal)
        self.vol_slider.setRange(0, 100)
        self.vol_slider.setValue(int(config.get("sound_volume", 70)))
        self.vol_slider.setMinimumWidth(100)
        self.vol_slider.valueChanged.connect(self._on_vol_changed)
        self.vol_slider.sliderReleased.connect(self._on_vol_released)
        sound_row.addWidget(self.vol_slider, 1)

        self.vol_label = QLabel(f"{self.vol_slider.value()}%")
        self.vol_label.setFixedWidth(40)
        sound_row.addWidget(self.vol_label)
        left_col.addLayout(sound_row)

        left_col.addSpacing(4)
        left_col.addWidget(QLabel("Фоновая анимация:"))
        self.bg_type_combo = QComboBox()
        for key, name in BG_ANIMATIONS:
            self.bg_type_combo.addItem(name, key)
        idx_bg = self.bg_type_combo.findData(config.get("bg_anim_type", "particles_waves"))
        if idx_bg >= 0:
            self.bg_type_combo.setCurrentIndex(idx_bg)
        self.bg_type_combo.currentIndexChanged.connect(self._on_bg_type)
        left_col.addWidget(self.bg_type_combo)

        self.bg_anim_cb = QCheckBox("Включить фоновую анимацию")
        self.bg_anim_cb.setChecked(config.get("bg_animation", True))
        self.bg_anim_cb.toggled.connect(self._on_bg_animation)
        left_col.addWidget(self.bg_anim_cb)

        self.snow_cb = QCheckBox("Снег на фоне")
        self.snow_cb.setChecked(config.get("snow_enabled", False))
        self.snow_cb.toggled.connect(self._on_snow)
        left_col.addWidget(self.snow_cb)

        self.garland_cb = QCheckBox("Новогодняя гирлянда сверху")
        self.garland_cb.setChecked(config.get("garland_enabled", False))
        self.garland_cb.toggled.connect(self._on_garland)
        left_col.addWidget(self.garland_cb)

        left_col.addSpacing(4)
        left_col.addWidget(QLabel("Поведение:"))
        self.notif_cb = QCheckBox("Показывать внутренние уведомления")
        self.notif_cb.setChecked(config.get("notifications", True))
        self.notif_cb.toggled.connect(self._on_notif)
        left_col.addWidget(self.notif_cb)

        self.monitor_cb = QCheckBox("Показывать мониторинг CPU/RAM в сайдбаре")
        self.monitor_cb.setChecked(config.get("show_monitor", True))
        self.monitor_cb.toggled.connect(self._on_monitor)
        left_col.addWidget(self.monitor_cb)

        self.autostart_cb = QCheckBox("Автозапуск с Windows (через Планировщик, без UAC)")
        self.autostart_cb.setChecked(is_autostart_enabled())
        self.autostart_cb.toggled.connect(self._on_autostart)
        left_col.addWidget(self.autostart_cb)

        self.check_updates_cb = QCheckBox("Проверять обновления при запуске")
        self.check_updates_cb.setChecked(config.get("check_updates_on_start", True))
        self.check_updates_cb.toggled.connect(self._on_check_updates)
        left_col.addWidget(self.check_updates_cb)

        left_col.addSpacing(8)
        btn_grid = QGridLayout()
        btn_grid.setSpacing(8)

        open_dir_btn = QPushButton("Открыть папку конфига")
        open_dir_btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        open_dir_btn.setMinimumHeight(32)
        open_dir_btn.clicked.connect(self._open_config_dir)

        log_btn = QPushButton("Журнал событий")
        log_btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        log_btn.setMinimumHeight(32)
        log_btn.clicked.connect(self._show_log)

        whats_new_btn = QPushButton("Что нового")
        whats_new_btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        whats_new_btn.setMinimumHeight(32)
        whats_new_btn.clicked.connect(self.whats_new_requested.emit)

        update_btn = QPushButton("Проверить обновления")
        update_btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        update_btn.setMinimumHeight(32)
        update_btn.clicked.connect(self.check_updates_requested.emit)

        btn_grid.addWidget(open_dir_btn, 0, 0)
        btn_grid.addWidget(log_btn, 0, 1)
        btn_grid.addWidget(whats_new_btn, 1, 0)
        btn_grid.addWidget(update_btn, 1, 1)
        btn_grid.setColumnStretch(0, 1)
        btn_grid.setColumnStretch(1, 1)
        left_col.addLayout(btn_grid)
        left_col.addStretch()

        columns.addLayout(left_col, 1)

        # --- ПРАВАЯ КОЛОНКА: Тема ---
        right_col = QVBoxLayout()
        right_col.setSpacing(8)

        right_col.addWidget(QLabel("Тема оформления:"))
        self.theme_combo = QComboBox()
        self.theme_combo.currentIndexChanged.connect(self._on_theme)
        right_col.addWidget(self.theme_combo)

        theme_btns = QHBoxLayout()
        theme_btns.setSpacing(8)

        self.new_theme_btn = QPushButton("Создать тему")
        self.new_theme_btn.setObjectName("Green")
        self.new_theme_btn.setMinimumHeight(32)
        self.new_theme_btn.setMinimumWidth(120)
        self.new_theme_btn.clicked.connect(self._create_custom_theme)
        theme_btns.addWidget(self.new_theme_btn)

        self.del_theme_btn = QPushButton("Удалить")
        self.del_theme_btn.setObjectName("Danger")
        self.del_theme_btn.setMinimumHeight(32)
        self.del_theme_btn.clicked.connect(self._delete_custom_theme)
        theme_btns.addWidget(self.del_theme_btn)
        theme_btns.addStretch()
        right_col.addLayout(theme_btns)

        right_col.addSpacing(4)
        right_col.addWidget(QLabel("Предпросмотр:"))
        self.preview = ThemePreview()
        self.preview.setMinimumSize(320, 230)
        self.preview.setMaximumHeight(260)
        self.preview.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        right_col.addWidget(self.preview)
        right_col.addStretch()

        columns.addLayout(right_col, 1)
        main_lay.addLayout(columns, 1)

        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet("background-color: rgba(255,255,255,0.08); border: none;")
        main_lay.addWidget(sep)

        is_admin = bool(ctypes.windll.shell32.IsUserAnAdmin())
        info = QLabel(
            f"Версия: {__version__}  •  "
            f"Права администратора: {'да' if is_admin else 'нет'}  •  "
            f"Конфиг: {APP_DIR / 'config.json'}"
        )
        info.setObjectName("Muted")
        info.setWordWrap(True)
        main_lay.addWidget(info)

        scroll.setWidget(content)
        root.addWidget(scroll)

        self._populate_themes()
        self._update_delete_btn_state()
        self._update_preview()

    def _play_preview(self, kind: str = "click"):
        play_ui_sound(
            kind,
            self.config.get("sounds_enabled", True),
            int(self.config.get("sound_volume", 70)),
        )

    def _update_preview(self):
        key = self.theme_combo.currentData() or self.config.get("theme", "dark")
        theme = get_theme(key, self.config)
        self.preview.set_theme(theme)

    def _show_log(self):
        self._play_preview("click")
        dlg = QDialog(self)
        dlg.setWindowTitle("Журнал событий")
        dlg.resize(520, 360)
        lay = QVBoxLayout(dlg)
        txt = QPlainTextEdit()
        txt.setReadOnly(True)
        events = get_recent_events(50)
        txt.setPlainText("\n".join(events) if events else "Пока событий нет.")
        lay.addWidget(txt)
        row = QHBoxLayout()
        clr = QPushButton("Очистить")
        clr.setObjectName("Danger")

        def _do_clear():
            clear_log()
            txt.setPlainText("Журнал очищен.")

        clr.clicked.connect(_do_clear)
        ok = QPushButton("Закрыть")
        ok.clicked.connect(dlg.accept)
        row.addWidget(clr)
        row.addStretch()
        row.addWidget(ok)
        lay.addLayout(row)
        dlg.exec()

    def _populate_themes(self):
        self.theme_combo.blockSignals(True)
        self.theme_combo.clear()
        all_themes = get_all_themes(self.config.get("custom_themes", {}))
        current = self.config.get("theme", "dark")
        selected_idx = 0
        for idx, (key, data) in enumerate(all_themes.items()):
            name = data.get("name", key)
            if key in self.config.get("custom_themes", {}):
                name = f"{name} (своя)"
            self.theme_combo.addItem(name, key)
            if key == current:
                selected_idx = idx
        self.theme_combo.setCurrentIndex(selected_idx)
        self.theme_combo.blockSignals(False)

    def _update_delete_btn_state(self):
        key = self.theme_combo.currentData()
        custom = self.config.get("custom_themes", {})
        self.del_theme_btn.setEnabled(bool(key and key in custom))

    def _create_custom_theme(self):
        self._play_preview("click")
        current_key = self.config.get("theme", "dark")
        base_theme = get_theme(current_key, self.config)
        dlg = CustomThemeDialog(base_theme=base_theme, parent=self)
        if dlg.exec() != CustomThemeDialog.Accepted:
            return
        theme_data = dlg.build_theme()
        key = f"custom_{uuid.uuid4().hex[:6]}"
        custom = self.config.setdefault("custom_themes", {})
        custom[key] = theme_data
        self.config["theme"] = key
        save_config(self.config)
        self._populate_themes()
        idx = self.theme_combo.findData(key)
        if idx >= 0:
            self.theme_combo.blockSignals(True)
            self.theme_combo.setCurrentIndex(idx)
            self.theme_combo.blockSignals(False)
        self._update_delete_btn_state()
        self._update_preview()
        self.theme_changed.emit(key)
        self.notify.emit(f"Тема «{theme_data['name']}» создана")

    def _delete_custom_theme(self):
        self._play_preview("click")
        key = self.theme_combo.currentData()
        custom = self.config.get("custom_themes", {})
        if not key or key not in custom:
            return
        name = custom[key].get("name", key)
        res = QMessageBox.question(
            self, "Удалить тему", f"Удалить свою тему «{name}»?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if res != QMessageBox.Yes:
            return
        custom.pop(key, None)
        if self.config.get("theme") == key:
            self.config["theme"] = "dark"
        save_config(self.config)
        self._populate_themes()
        self._update_delete_btn_state()
        self._update_preview()
        self.theme_changed.emit(self.config.get("theme", "dark"))
        self.notify.emit(f"Тема «{name}» удалена")

    def _on_theme(self):
        key = self.theme_combo.currentData()
        if not key:
            return
        self._play_preview("click")
        self.config["theme"] = key
        save_config(self.config)
        self._update_delete_btn_state()
        self._update_preview()
        self.theme_changed.emit(key)

    def _on_view_mode(self):
        key = self.view_combo.currentData()
        self._play_preview("click")
        self.config["view_mode"] = key
        save_config(self.config)
        self.view_mode_changed.emit(key)

    def _on_circle_size(self):
        key = self.size_combo.currentData()
        self._play_preview("click")
        self.config["circle_size"] = key
        save_config(self.config)
        self.circle_size_changed.emit(key)

    def _on_sounds(self, checked: bool):
        self.config["sounds_enabled"] = checked
        save_config(self.config)
        if checked:
            self._play_preview("toggle_on")

    def _on_vol_changed(self, value: int):
        self.vol_label.setText(f"{value}%")
        self.config["sound_volume"] = value
        save_config(self.config)
        self.sound_volume_changed.emit(value)

    def _on_vol_released(self):
        self._play_preview("click")

    def _on_bg_type(self):
        key = self.bg_type_combo.currentData()
        self._play_preview("click")
        self.config["bg_anim_type"] = key
        save_config(self.config)
        self.bg_anim_type_changed.emit(key)

    def _on_bg_animation(self, checked: bool):
        self._play_preview("click")
        self.config["bg_animation"] = checked
        save_config(self.config)
        self.bg_animation_changed.emit(checked)

    def _on_snow(self, checked: bool):
        self._play_preview("click")
        self.config["snow_enabled"] = checked
        save_config(self.config)
        self.snow_changed.emit(checked)

    def _on_garland(self, checked: bool):
        self._play_preview("click")
        self.config["garland_enabled"] = checked
        save_config(self.config)
        self.garland_changed.emit(checked)

    def _on_notif(self, checked: bool):
        self._play_preview("click")
        self.config["notifications"] = checked
        save_config(self.config)

    def _on_monitor(self, checked: bool):
        self._play_preview("click")
        self.config["show_monitor"] = checked
        save_config(self.config)
        self.monitor_changed.emit(checked)

    def _on_autostart(self, checked: bool):
        ok, msg = enable_autostart() if checked else disable_autostart()
        if ok:
            self._play_preview("toggle_on" if checked else "toggle_off")
            self.config["autostart"] = checked
            save_config(self.config)
            self.autostart_changed.emit(checked)
            self.notify.emit("Автозапуск включён" if checked else "Автозапуск отключён")
        else:
            self._play_preview("error")
            self.autostart_cb.blockSignals(True)
            self.autostart_cb.setChecked(not checked)
            self.autostart_cb.blockSignals(False)
            self.notify.emit(f"Ошибка автозапуска: {msg or 'нужны права администратора'}")

    def _on_check_updates(self, checked: bool):
        self.config["check_updates_on_start"] = checked
        save_config(self.config)

    def _open_config_dir(self):
        self._play_preview("click")
        APP_DIR.mkdir(parents=True, exist_ok=True)
        os.startfile(str(APP_DIR))