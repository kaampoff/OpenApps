THEMES = {
    "dark": {
        "name": "Тёмная",
        "bg": "#18191c",
        "card": "#23252a",
        "card_hover": "#2c2f36",
        "text": "#e6e6e6",
        "muted": "#8b8f98",
        "accent": "#4c8bf5",
        "border": "#30333a",
        "input_bg": "#1c1e22",
        "btn_off": "#23252a",
        "btn_off_hover": "#2c2f36",
        "btn_off_border": "#363a42",
        "btn_on": "#2ecc71",
        "btn_on_hover": "#27ae60",
        "btn_on_border": "#58e391",
        "btn_on_text": "#081c10",
        "festive": False,
    },
    "dark_green": {
        "name": "Чёрно-зелёная",
        "bg": "#111814",
        "card": "#1a241e",
        "card_hover": "#223228",
        "text": "#e2f0e6",
        "muted": "#7f9987",
        "accent": "#2ecc71",
        "border": "#27392d",
        "input_bg": "#141d18",
        "btn_off": "#18241d",
        "btn_off_hover": "#213227",
        "btn_off_border": "#2b4434",
        "btn_on": "#2ecc71",
        "btn_on_hover": "#27ae60",
        "btn_on_border": "#65eb9a",
        "btn_on_text": "#081c10",
        "festive": False,
    },
    "black_white": {
        "name": "Чёрно-белая",
        "bg": "#111111",
        "card": "#1c1c1c",
        "card_hover": "#272727",
        "text": "#f0f0f0",
        "muted": "#888888",
        "accent": "#ffffff",
        "border": "#2e2e2e",
        "input_bg": "#161616",
        "btn_off": "#1b1b1b",
        "btn_off_hover": "#272727",
        "btn_off_border": "#3a3a3a",
        "btn_on": "#f2f2f2",
        "btn_on_hover": "#dcdcdc",
        "btn_on_border": "#ffffff",
        "btn_on_text": "#111111",
        "festive": False,
    },
    "light": {
        "name": "Светлая",
        "bg": "#f3f4f6",
        "card": "#ffffff",
        "card_hover": "#f9fafb",
        "text": "#1f2328",
        "muted": "#667085",
        "accent": "#2563eb",
        "border": "#d0d7de",
        "input_bg": "#f8f9fa",
        "btn_off": "#e5e7eb",
        "btn_off_hover": "#d8dce2",
        "btn_off_border": "#c4c9d1",
        "btn_on": "#2ecc71",
        "btn_on_hover": "#27ae60",
        "btn_on_border": "#16a34a",
        "btn_on_text": "#081c10",
        "festive": False,
    },
    "new_year": {
        "name": "Новогодняя",
        "bg": "#0b1612",
        "card": "#13241d",
        "card_hover": "#1a3027",
        "text": "#f1f7f4",
        "muted": "#8fb3a3",
        "accent": "#ffd166",
        "border": "#254236",
        "input_bg": "#0f1e18",
        "btn_off": "#12231c",
        "btn_off_hover": "#1b3228",
        "btn_off_border": "#2a4a3c",
        "btn_on": "#2ecc71",
        "btn_on_hover": "#27ae60",
        "btn_on_border": "#ffd166",
        "btn_on_text": "#071a0f",
        "festive": True,
    },
}


def build_stylesheet(theme_key: str) -> str:
    t = THEMES.get(theme_key, THEMES["dark"])
    return f"""
    QMainWindow, QWidget#Page, QWidget#Central {{
        background-color: {t['bg']};
        color: {t['text']};
        font-family: "Segoe UI", sans-serif;
        font-size: 13px;
    }}

    QWidget {{
        color: {t['text']};
        font-family: "Segoe UI", sans-serif;
        font-size: 13px;
    }}

    QLabel, QCheckBox {{
        background: transparent;
        border: none;
    }}

    QTabWidget::pane {{
        border: 1px solid {t['border']};
        border-radius: 10px;
        top: -1px;
        background: {t['bg']};
    }}

    QTabBar::tab {{
        background: transparent;
        color: {t['muted']};
        padding: 8px 18px;
        margin-right: 4px;
        border-radius: 8px;
    }}

    QTabBar::tab:selected {{
        background: {t['card']};
        color: {t['text']};
        border: 1px solid {t['border']};
    }}

    QTabBar::tab:hover:!selected {{
        color: {t['text']};
    }}

    QFrame#Card {{
        background-color: {t['card']};
        border: 1px solid {t['border']};
        border-radius: 12px;
    }}

    QLabel#Muted {{
        color: {t['muted']};
    }}

    QPushButton {{
        background-color: {t['input_bg']};
        color: {t['text']};
        border: 1px solid {t['border']};
        border-radius: 8px;
        padding: 6px 14px;
        font-weight: 600;
    }}

    QPushButton:hover {{
        background-color: {t['card_hover']};
    }}

    QPushButton#Green {{
        background-color: #2ecc71;
        color: #081c10;
        border: none;
    }}

    QPushButton#Green:hover {{
        background-color: #27ae60;
    }}

    QPushButton#Danger {{
        background-color: #e74c3c;
        color: #ffffff;
        border: none;
    }}

    QPushButton#Danger:hover {{
        background-color: #c0392b;
    }}

    QPushButton#CircleBtn {{
        background-color: {t['btn_off']};
        color: {t['text']};
        border: 3px solid {t['btn_off_border']};
        border-radius: 68px;
        padding: 0px;
    }}

    QPushButton#CircleBtn:hover {{
        background-color: {t['btn_off_hover']};
        border-color: {t['muted']};
    }}

    QPushButton#CircleBtn[state="on"] {{
        background-color: {t['btn_on']};
        color: {t['btn_on_text']};
        border: 3px solid {t['btn_on_border']};
    }}

    QPushButton#CircleBtn[state="on"]:hover {{
        background-color: {t['btn_on_hover']};
        border-color: {t['btn_on_border']};
    }}

    QPushButton#CircleBtn[state="busy"] {{
        border-color: {t['accent']};
    }}

    QPushButton:disabled {{
        opacity: 0.65;
    }}

    QLineEdit, QComboBox {{
        background-color: {t['input_bg']};
        color: {t['text']};
        border: 1px solid {t['border']};
        border-radius: 8px;
        padding: 6px 10px;
    }}

    QScrollArea {{
        border: none;
        background: transparent;
    }}

    QScrollArea > QWidget > QWidget {{
        background: transparent;
    }}

    QLabel#Toast {{
        background-color: {t['card']};
        color: {t['text']};
        border: 1px solid {t['accent']};
        border-radius: 10px;
        padding: 10px 18px;
        font-weight: 600;
    }}

    QMenu {{
        background-color: {t['card']};
        color: {t['text']};
        border: 1px solid {t['border']};
        padding: 4px;
    }}

    QMenu::item:selected {{
        background-color: {t['card_hover']};
        border-radius: 4px;
    }}
    """