THEMES = {
    "dark": {
        "name": "Тёмная (Лайм)",
        "dark_base": True,
        "bg": "#0c0f12",
        "sidebar": "#12161a",
        "card": "#1a2026",
        "card_hover": "#232b33",
        "text": "#f2f5f7",
        "muted": "#8b959e",
        "accent": "#c6ff00",
        "border": "#28323b",
        "input_bg": "#141a1f",
        "btn_off": "#1a2026",
        "btn_off_hover": "#252e37",
        "btn_off_border": "#33404b",
        "btn_on": "#c6ff00",
        "btn_on_hover": "#b4eb00",
        "btn_on_border": "#d9ff4d",
        "btn_on_text": "#0a1200",
        "glow": "#c6ff00",
        "anim_colors": ["#c6ff00", "#ffd84d", "#9dff00"],
        "festive": False,
    },
    "dark_green": {
        "name": "Чёрно-зелёная",
        "dark_base": True,
        "bg": "#0d1510",
        "sidebar": "#121d16",
        "card": "#18271e",
        "card_hover": "#213528",
        "text": "#f1f8f3",
        "muted": "#82a390",
        "accent": "#c6ff00",
        "border": "#263f30",
        "input_bg": "#111b14",
        "btn_off": "#16251c",
        "btn_off_hover": "#1f3427",
        "btn_off_border": "#2b4736",
        "btn_on": "#c6ff00",
        "btn_on_hover": "#b4eb00",
        "btn_on_border": "#d9ff4d",
        "btn_on_text": "#0a1200",
        "glow": "#c6ff00",
        "anim_colors": ["#c6ff00", "#2ecc71", "#ffd84d"],
        "festive": False,
    },
    "black_white": {
        "name": "Чёрно-белая",
        "dark_base": True,
        "bg": "#0d0d0d",
        "sidebar": "#141414",
        "card": "#1b1b1b",
        "card_hover": "#262626",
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
        "anim_colors": ["#ffffff", "#cccccc", "#888888"],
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
        "anim_colors": ["#d4d94a", "#9bbf00", "#e8e8e8"],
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
        "accent": "#ffd166",
        "border": "#284a3b",
        "input_bg": "#0e1c16",
        "btn_off": "#13261d",
        "btn_off_hover": "#1c3629",
        "btn_off_border": "#2b4f3f",
        "btn_on": "#c6ff00",
        "btn_on_hover": "#b4eb00",
        "btn_on_border": "#ffd166",
        "btn_on_text": "#0a1200",
        "glow": "#ffd166",
        "anim_colors": ["#ffd166", "#c6ff00", "#ff6b6b"],
        "festive": True,
    },
}


def build_stylesheet(theme_key: str) -> str:
    t = THEMES.get(theme_key, THEMES["dark"])

    sidebar_rgba = "rgba(18, 22, 26, 0.55)" if t.get("dark_base", True) else "rgba(233, 235, 239, 0.65)"
    card_rgba = "rgba(26, 32, 38, 0.72)" if t.get("dark_base", True) else "rgba(255, 255, 255, 0.78)"
    hover_rgba = "rgba(255, 255, 255, 0.07)" if t.get("dark_base", True) else "rgba(0, 0, 0, 0.05)"
    active_rgba = "rgba(255, 255, 255, 0.10)" if t.get("dark_base", True) else "rgba(0, 0, 0, 0.08)"

    return f"""
    QMainWindow, QWidget#Central {{
        background-color: {t['bg']};
        color: {t['text']};
        font-family: "Segoe UI", sans-serif;
        font-size: 13px;
    }}

    QWidget#Page, QStackedWidget, QScrollArea, QScrollArea > QWidget > QWidget {{
        background: transparent;
        border: none;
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
        background-color: {sidebar_rgba};
        border-right: 1px solid {t['border']};
    }}

    QLabel#SidebarTitle {{
        font-size: 16px;
        font-weight: 800;
        color: {t['text']};
    }}

    QLabel#SidebarBadge {{
        font-size: 11px;
        font-weight: 700;
        color: {t['btn_on_text']};
        background-color: {t['accent']};
        border-radius: 6px;
        padding: 2px 6px;
    }}

    QFrame#SidebarStat {{
        background-color: {card_rgba};
        border: 1px solid {t['border']};
        border-radius: 10px;
    }}

    QPushButton#NavBtn {{
        background-color: transparent;
        color: {t['text']};
        border: none;
        border-radius: 10px;
        padding: 0px;
    }}

    QPushButton#NavBtn:hover {{
        background-color: {hover_rgba};
    }}

    QPushButton#NavBtn[active="true"] {{
        background-color: {active_rgba};
    }}

    QFrame#Card {{
        background-color: {card_rgba};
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