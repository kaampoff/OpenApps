from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from core.theme import THEMES, make_custom_theme
from ui.theme_preview import ThemePreview


class ColorRow(QWidget):
    changed = Signal()

    def __init__(self, label: str, initial_hex: str, parent=None):
        super().__init__(parent)
        self._color = initial_hex

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        name_label = QLabel(label)
        name_label.setFixedWidth(180)
        layout.addWidget(name_label)

        self.swatch = QPushButton()
        self.swatch.setFixedSize(36, 24)
        self.swatch.setCursor(Qt.PointingHandCursor)
        self.swatch.clicked.connect(self._pick)
        layout.addWidget(self.swatch)

        self.hex_edit = QLineEdit(initial_hex)
        self.hex_edit.setFixedWidth(92)
        self.hex_edit.textChanged.connect(self._on_hex_changed)
        layout.addWidget(self.hex_edit)
        layout.addStretch()

        self._refresh_swatch()

    def _refresh_swatch(self):
        col = QColor(self._color)
        if not col.isValid():
            col = QColor("#000000")
        self.swatch.setStyleSheet(
            f"background-color: {col.name()}; "
            f"border: 1px solid rgba(255,255,255,0.25); border-radius: 6px;"
        )

    def _on_hex_changed(self, text: str):
        val = text.strip()
        if not val.startswith("#"):
            val = "#" + val
        if len(val) in (4, 7):
            col = QColor(val)
            if col.isValid():
                self._color = col.name()
                self._refresh_swatch()
                self.changed.emit()

    def _pick(self):
        col = QColorDialog.getColor(QColor(self._color), self, "Выберите цвет")
        if col.isValid():
            self._color = col.name()
            self.hex_edit.blockSignals(True)
            self.hex_edit.setText(self._color)
            self.hex_edit.blockSignals(False)
            self._refresh_swatch()
            self.changed.emit()

    def color(self) -> str:
        col = QColor(self.hex_edit.text().strip())
        if col.isValid():
            return col.name()
        return self._color

    def set_color(self, hex_color: str):
        col = QColor(hex_color)
        if not col.isValid():
            return
        self._color = col.name()
        self.hex_edit.blockSignals(True)
        self.hex_edit.setText(self._color)
        self.hex_edit.blockSignals(False)
        self._refresh_swatch()
        self.changed.emit()


class CustomThemeDialog(QDialog):
    def __init__(self, base_theme: dict | None = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Создать свою тему")
        self.setMinimumSize(860, 560)

        base = base_theme or {}

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 14)
        root.setSpacing(10)

        content_row = QHBoxLayout()
        content_row.setSpacing(16)

        left_col = QVBoxLayout()
        left_col.setSpacing(8)

        left_col.addWidget(QLabel("Название темы:"))
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Например: Моя неоновая тема")
        left_col.addWidget(self.name_edit)

        presets_row = QHBoxLayout()
        presets_row.setSpacing(6)
        presets_row.addWidget(QLabel("Пресеты:"))
        for label, key in (
            ("Тёмная", "dark"),
            ("Светлая", "light"),
            ("Кибер", "cyber"),
            ("Матрица", "matrix"),
        ):
            b = QPushButton(label)
            b.clicked.connect(lambda _, k=key: self._apply_preset(k))
            presets_row.addWidget(b)
        presets_row.addStretch()
        left_col.addLayout(presets_row)

        self.dark_cb = QCheckBox("Тёмная основа (светлый текст на тёмном фоне)")
        self.dark_cb.setChecked(bool(base.get("dark_base", True)))
        self.dark_cb.toggled.connect(lambda _: self._update_preview())
        left_col.addWidget(self.dark_cb)

        alpha_row = QHBoxLayout()
        alpha_row.addWidget(QLabel("Прозрачность сайдбара:"))
        self.alpha_spin = QDoubleSpinBox()
        self.alpha_spin.setRange(0.2, 1.0)
        self.alpha_spin.setSingleStep(0.05)
        self.alpha_spin.setValue(float(base.get("sidebar_alpha", 0.62)))
        self.alpha_spin.valueChanged.connect(lambda _: self._update_preview())
        alpha_row.addWidget(self.alpha_spin)
        alpha_row.addStretch()
        left_col.addLayout(alpha_row)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        rows_layout = QVBoxLayout(content)
        rows_layout.setContentsMargins(0, 0, 0, 0)
        rows_layout.setSpacing(8)

        self.rows: dict[str, ColorRow] = {}
        fields = [
            ("bg", "Основной фон", base.get("bg", "#090c0f")),
            ("sidebar", "Фон боковой панели", base.get("sidebar", "#10151a")),
            ("card", "Карточки / панели", base.get("card", "#171e24")),
            ("text", "Основной текст", base.get("text", "#f3f6f8")),
            ("muted", "Второстепенный текст", base.get("muted", "#8a96a0")),
            ("accent", "Акцент (иконки, обводка)", base.get("accent", "#c6ff00")),
            ("border", "Границы", base.get("border", "#25313b")),
            ("btn_on", "Кнопка ВКЛ — фон", base.get("btn_on", "#c6ff00")),
            ("btn_on_text", "Кнопка ВКЛ — текст", base.get("btn_on_text", "#0a1200")),
            ("btn_off", "Кнопка ВЫКЛ — фон", base.get("btn_off", "#182027")),
            ("glow", "Цвет свечения", base.get("glow", base.get("btn_on", "#c6ff00"))),
            ("anim1", "Анимация — цвет 1", (base.get("anim_colors") or ["#c6ff00"])[0]),
            (
                "anim2",
                "Анимация — цвет 2",
                (base.get("anim_colors") or ["#c6ff00", "#ffd84d"])[1]
                if len(base.get("anim_colors") or []) > 1
                else "#ffd84d",
            ),
        ]
        for key, label, default_hex in fields:
            row = ColorRow(label, default_hex)
            row.changed.connect(self._update_preview)
            rows_layout.addWidget(row)
            self.rows[key] = row

        rows_layout.addStretch()
        scroll.setWidget(content)
        left_col.addWidget(scroll, 1)
        content_row.addLayout(left_col, 1)

        right_col = QVBoxLayout()
        right_col.setSpacing(8)
        right_col.addWidget(QLabel("Предпросмотр:"))
        self.preview = ThemePreview()
        right_col.addWidget(self.preview)
        right_col.addStretch()
        content_row.addLayout(right_col)

        root.addLayout(content_row, 1)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText("Сохранить")
        buttons.button(QDialogButtonBox.Cancel).setText("Отмена")
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

        self._update_preview()

    def _apply_preset(self, key: str):
        t = THEMES.get(key)
        if not t:
            return
        self.dark_cb.blockSignals(True)
        self.dark_cb.setChecked(bool(t.get("dark_base", True)))
        self.dark_cb.blockSignals(False)

        self.alpha_spin.blockSignals(True)
        self.alpha_spin.setValue(float(t.get("sidebar_alpha", 0.62)))
        self.alpha_spin.blockSignals(False)

        for k, field in (
            ("bg", "bg"),
            ("sidebar", "sidebar"),
            ("card", "card"),
            ("text", "text"),
            ("muted", "muted"),
            ("accent", "accent"),
            ("border", "border"),
            ("btn_on", "btn_on"),
            ("btn_on_text", "btn_on_text"),
            ("btn_off", "btn_off"),
            ("glow", "glow"),
        ):
            if k in self.rows and field in t:
                self.rows[k].set_color(t[field])

        anim = t.get("anim_colors") or ["#c6ff00", "#ffd84d"]
        if "anim1" in self.rows:
            self.rows["anim1"].set_color(anim[0])
        if "anim2" in self.rows:
            self.rows["anim2"].set_color(anim[1] if len(anim) > 1 else "#ffd84d")

        self._update_preview()

    def _build_theme_dict(self) -> dict:
        name = self.name_edit.text().strip() or "Моя тема"
        dark = self.dark_cb.isChecked()
        c = {k: row.color() for k, row in self.rows.items()}
        return make_custom_theme(
            name=name,
            dark_base=dark,
            bg=c["bg"],
            sidebar=c["sidebar"],
            card=c["card"],
            text=c["text"],
            muted=c["muted"],
            accent=c["accent"],
            border=c["border"],
            btn_on=c["btn_on"],
            btn_on_text=c["btn_on_text"],
            btn_off=c["btn_off"],
            anim1=c["anim1"],
            anim2=c["anim2"],
            glow=c["glow"],
            sidebar_alpha=self.alpha_spin.value(),
        )

    def _update_preview(self):
        self.preview.set_theme(self._build_theme_dict())

    def _on_accept(self):
        if not self.name_edit.text().strip():
            QMessageBox.warning(self, "Тема", "Введите название темы.")
            return
        self.accept()

    def build_theme(self) -> dict:
        return self._build_theme_dict()