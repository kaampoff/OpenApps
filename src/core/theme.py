THEMES = {
    "dark": {
        "name": "Тёмная",
        "dark_base": True,
        "bg": "#141518",
        "sidebar": "#1b1d21",
        "card": "#22252b",
        "card_hover": "#2b2f36",
        "text": "#f2f3f5",
        "muted": "#8b9098",
        "accent": "#ffffff",
        "border": "#30343c",
        "input_bg": "#1a1c20",
        "btn_off": "#22252b",
        "btn_off_hover": "#2c3038",
        "btn_off_border": "#3a3f48",
        "btn_on": "#ffffff",
        "btn_on_hover": "#e6e6e6",
        "btn_on_border": "#ffffff",
        "btn_on_text": "#111111",
        "glow": "#ffffff",
        "festive": False,
    },
    "dark_green": {
        "name": "Чёрно-зелёная",
        "dark_base": True,
        "bg": "#0f1612",
        "sidebar": "#14201a",
        "card": "#1a2820",
        "card_hover": "#22342a",
        "text": "#f1f7f3",
        "muted": "#84a190",
        "accent": "#ffffff",
        "border": "#294033",
        "input_bg": "#121d17",
        "btn_off": "#17251d",
        "btn_off_hover": "#203428",
        "btn_off_border": "#2c4737",
        "btn_on": "#ffffff",
        "btn_on_hover": "#e8f2ec",
        "btn_on_border": "#ffffff",
        "btn_on_text": "#0f2418",
        "glow": "#ffffff",
        "festive": False,
    },
    "black_white": {
        "name": "Чёрно-белая",
        "dark_base": True,
        "bg": "#0e0e0e",
        "sidebar": "#151515",
        "card": "#1c1c1c",
        "card_hover": "#272727",
        "text": "#f5f5f5",
        "muted": "#8c8c8c",
        "accent": "#ffffff",
        "border": "#2e2e2e",
        "input_bg": "#151515",
        "btn_off": "#1b1b1b",
        "btn_off_hover": "#272727",
        "btn_off_border": "#3a3a3a",
        "btn_on": "#ffffff",
        "btn_on_hover": "#e0e0e0",
        "btn_on_border": "#ffffff",
        "btn_on_text": "#111111",
        "glow": "#ffffff",
        "festive": False,
    },
    "light": {
        "name": "Светлая",
        "dark_base": False,
        "bg": "#f4f5f7",
        "sidebar": "#e9ebef",
        "card": "#ffffff",
        "card_hover": "#f0f2f5",
        "text": "#15171a",
        "muted": "#606670",
        "accent": "#111111",
        "border": "#d0d4dc",
        "input_bg": "#ffffff",
        "btn_off": "#e2e5ea",
        "btn_off_hover": "#d5d9e0",
        "btn_off_border": "#bfc5cf",
        "btn_on": "#111111",
        "btn_on_hover": "#000000",
        "btn_on_border": "#111111",
        "btn_on_text": "#ffffff",
        "glow": "#111111",
        "festive": False,
    },
    "new_year": {
        "name": "Новогодняя",
        "dark_base": True,
        "bg": "#0a1510",
        "sidebar": "#10211a",
        "card": "#152a20",
        "card_hover": "#1d382b",
        "text": "#f4faf7",
        "muted": "#8cb2a2",
        "accent": "#ffffff",
        "border": "#284a3b",
        "input_bg": "#0e1c16",
        "btn_off": "#13261d",
        "btn_off_hover": "#1c3629",
        "btn_off_border": "#2b4f3f",
        "btn_on": "#ffffff",
        "btn_on_hover": "#eaf5ef",
        "btn_on_border": "#ffd166",
        "btn_on_text": "#0b1f14",
        "glow": "#ffd166",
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

    QFrame#Sidebar {{
        background-color: {t['sidebar']};
        border-right: 1px solid {t['border']};
    }}

    QPushButton#NavBtn {{
        background-color: transparent;
        color: {t['muted']};
        border: none;
        border-radius: 10px;
        padding: 10px 14px;
        text-align: left;
        font-size: 14px;
        font-weight: 600;
    }}

    QPushButton#NavBtn:hover {{
        background-color: {t['card_hover']};
        color: {t['text']};
    }}

    QPushButton#NavBtn[active="true"] {{
        background-color: {t['card']};
        color: {t['text']};
        font-weight: 700;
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
        background-color: {t['btn_on']};
        color: {t['btn_on_text']};
        border: 1px solid {t['btn_on_border']};
    }}

    QPushButton#Green:hover {{
        background-color: {t['btn_on_hover']};
    }}

    QPushButton#Danger {{
        background-color: #d93838;
        color: #ffffff;
        border: none;
    }}

    QPushButton#Danger:hover {{
        background-color: #b82c2c;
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