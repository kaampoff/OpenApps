def _clamp(v: int) -> int:
    return max(0, min(255, v))


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = (hex_color or "#000000").strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) != 6:
        return 0, 0, 0
    try:
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    except ValueError:
        return 0, 0, 0


def rgb_to_hex(r: int, g: int, b: int) -> str:
    return f"#{_clamp(r):02x}{_clamp(g):02x}{_clamp(b):02x}"


def hex_to_rgba(hex_color: str, alpha: float) -> str:
    r, g, b = hex_to_rgb(hex_color)
    return f"rgba({r}, {g}, {b}, {alpha:.2f})"


def mix_hex(c1: str, c2: str, t: float) -> str:
    r1, g1, b1 = hex_to_rgb(c1)
    r2, g2, b2 = hex_to_rgb(c2)
    return rgb_to_hex(
        int(r1 + (r2 - r1) * t),
        int(g1 + (g2 - g1) * t),
        int(b1 + (b2 - b1) * t),
    )


THEMES = {
    "dark": {
        "name": "Тёмная (Лайм)",
        "dark_base": True,
        "bg": "#090c0f",
        "sidebar": "#10151a",
        "sidebar_alpha": 0.62,
        "card": "#171e24",
        "card_hover": "#202a32",
        "text": "#f3f6f8",
        "muted": "#8a96a0",
        "accent": "#c6ff00",
        "border": "#25313b",
        "input_bg": "#12181e",
        "btn_off": "#182027",
        "btn_off_hover": "#222d36",
        "btn_off_border": "#32414d",
        "btn_on": "#c6ff00",
        "btn_on_hover": "#b4eb00",
        "btn_on_border": "#dcff66",
        "btn_on_text": "#0a1200",
        "glow": "#c6ff00",
        "anim_colors": ["#c6ff00", "#ffd84d", "#9dff00"],
        "festive": False,
    },
    "dark_green": {
        "name": "Чёрно-зелёная",
        "dark_base": True,
        "bg": "#0a120d",
        "sidebar": "#101c15",
        "sidebar_alpha": 0.62,
        "card": "#16261d",
        "card_hover": "#1f3428",
        "text": "#f1f8f3",
        "muted": "#82a390",
        "accent": "#c6ff00",
        "border": "#243d2e",
        "input_bg": "#0f1a13",
        "btn_off": "#15241b",
        "btn_off_hover": "#1e3326",
        "btn_off_border": "#2b4736",
        "btn_on": "#c6ff00",
        "btn_on_hover": "#b4eb00",
        "btn_on_border": "#dcff66",
        "btn_on_text": "#0a1200",
        "glow": "#c6ff00",
        "anim_colors": ["#c6ff00", "#2ecc71", "#ffd84d"],
        "festive": False,
    },
    "black_white": {
        "name": "Чёрно-белая",
        "dark_base": True,
        "bg": "#0b0b0b",
        "sidebar": "#121212",
        "sidebar_alpha": 0.62,
        "card": "#1a1a1a",
        "card_hover": "#252525",
        "text": "#f5f5f5",
        "muted": "#8c8c8c",
        "accent": "#ffffff",
        "border": "#2c2c2c",
        "input_bg": "#141414",
        "btn_off": "#1b1b1b",
        "btn_off_hover": "#272727",
        "btn_off_border": "#3a3a3a",
        "btn_on": "#ffffff",
        "btn_on_hover": "#e0e0e0",
        "btn_on_border": "#ffffff",
        "btn_on_text": "#111111",
        "glow": "#ffffff",
        "anim_colors": ["#ffffff", "#bdbdbd", "#7a7a7a"],
        "festive": False,
    },
    "light": {
        "name": "Светлая",
        "dark_base": False,
        "bg": "#f2f4f7",
        "sidebar": "#e6e9ef",
        "sidebar_alpha": 0.72,
        "card": "#ffffff",
        "card_hover": "#eef1f5",
        "text": "#15171a",
        "muted": "#606670",
        "accent": "#111111",
        "border": "#cdd3dc",
        "input_bg": "#ffffff",
        "btn_off": "#e2e5ea",
        "btn_off_hover": "#d5d9e0",
        "btn_off_border": "#bfc5cf",
        "btn_on": "#111111",
        "btn_on_hover": "#000000",
        "btn_on_border": "#111111",
        "btn_on_text": "#ffffff",
        "glow": "#111111",
        "anim_colors": ["#8a8f98", "#c4c9d2", "#e2e5ea"],
        "festive": False,
    },
    "new_year": {
        "name": "Новогодняя",
        "dark_base": True,
        "bg": "#08120d",
        "sidebar": "#0e1f17",
        "sidebar_alpha": 0.62,
        "card": "#14281e",
        "card_hover": "#1c3629",
        "text": "#f4faf7",
        "muted": "#8cb2a2",
        "accent": "#ffd166",
        "border": "#264737",
        "input_bg": "#0c1913",
        "btn_off": "#12241b",
        "btn_off_hover": "#1b3427",
        "btn_off_border": "#2a4c3c",
        "btn_on": "#c6ff00",
        "btn_on_hover": "#b4eb00",
        "btn_on_border": "#ffd166",
        "btn_on_text": "#0a1200",
        "glow": "#ffd166",
        "anim_colors": ["#ffd166", "#c6ff00", "#ff6b6b"],
        "festive": True,
    },
    "cyber": {
        "name": "Киберпанк (Неон)",
        "dark_base": True,
        "bg": "#0c0714",
        "sidebar": "#140d21",
        "sidebar_alpha": 0.62,
        "card": "#1b112d",
        "card_hover": "#26183d",
        "text": "#f5efff",
        "muted": "#9d8cb8",
        "accent": "#ff2ef5",
        "border": "#33214f",
        "input_bg": "#150d24",
        "btn_off": "#1d1231",
        "btn_off_hover": "#2a1a45",
        "btn_off_border": "#3c2760",
        "btn_on": "#ff2ef5",
        "btn_on_hover": "#e61fd9",
        "btn_on_border": "#ff8df9",
        "btn_on_text": "#150215",
        "glow": "#ff2ef5",
        "anim_colors": ["#ff2ef5", "#00f0ff", "#9d4dff"],
        "festive": False,
    },
    "sunset": {
        "name": "Закат",
        "dark_base": True,
        "bg": "#160b0d",
        "sidebar": "#211114",
        "sidebar_alpha": 0.62,
        "card": "#2b161a",
        "card_hover": "#3a1e24",
        "text": "#fff3eb",
        "muted": "#bf9b8d",
        "accent": "#ff7a45",
        "border": "#4a2a24",
        "input_bg": "#1e1012",
        "btn_off": "#2d181b",
        "btn_off_hover": "#3d2024",
        "btn_off_border": "#54302f",
        "btn_on": "#ff7a45",
        "btn_on_hover": "#e66533",
        "btn_on_border": "#ffb08f",
        "btn_on_text": "#240d04",
        "glow": "#ff7a45",
        "anim_colors": ["#ff7a45", "#ffd166", "#ff3d7f"],
        "festive": False,
    },
    "ocean": {
        "name": "Океан",
        "dark_base": True,
        "bg": "#07111a",
        "sidebar": "#0c1b28",
        "sidebar_alpha": 0.62,
        "card": "#112636",
        "card_hover": "#183449",
        "text": "#eef7ff",
        "muted": "#84a6bf",
        "accent": "#2ec5ff",
        "border": "#1c3d55",
        "input_bg": "#0b1824",
        "btn_off": "#122838",
        "btn_off_hover": "#1a374c",
        "btn_off_border": "#244c66",
        "btn_on": "#2ec5ff",
        "btn_on_hover": "#1fb2eb",
        "btn_on_border": "#8ce1ff",
        "btn_on_text": "#04141f",
        "glow": "#2ec5ff",
        "anim_colors": ["#2ec5ff", "#4df2c8", "#7aa8ff"],
        "festive": False,
    },
    "midnight": {
        "name": "Тёмно-синяя",
        "dark_base": True,
        "bg": "#070a12",
        "sidebar": "#0d121f",
        "sidebar_alpha": 0.62,
        "card": "#131a2b",
        "card_hover": "#1c263d",
        "text": "#eef2ff",
        "muted": "#8c99ba",
        "accent": "#6f8cff",
        "border": "#232f4b",
        "input_bg": "#0c111d",
        "btn_off": "#141c2f",
        "btn_off_hover": "#1d2842",
        "btn_off_border": "#293756",
        "btn_on": "#6f8cff",
        "btn_on_hover": "#5a79f2",
        "btn_on_border": "#a7b9ff",
        "btn_on_text": "#081029",
        "glow": "#6f8cff",
        "anim_colors": ["#6f8cff", "#8c6fff", "#4dd8ff"],
        "festive": False,
    },
    "coffee": {
        "name": "Кофейная",
        "dark_base": True,
        "bg": "#120e0a",
        "sidebar": "#1b1510",
        "sidebar_alpha": 0.62,
        "card": "#241c15",
        "card_hover": "#31261d",
        "text": "#f7efe6",
        "muted": "#b09d88",
        "accent": "#d9a066",
        "border": "#3d2f23",
        "input_bg": "#19130e",
        "btn_off": "#261e16",
        "btn_off_hover": "#34291e",
        "btn_off_border": "#47382a",
        "btn_on": "#d9a066",
        "btn_on_hover": "#c48c53",
        "btn_on_border": "#f0c596",
        "btn_on_text": "#1d1105",
        "glow": "#d9a066",
        "anim_colors": ["#d9a066", "#ffd84d", "#c97b3f"],
        "festive": False,
    },
    "crimson": {
        "name": "Багровая",
        "dark_base": True,
        "bg": "#120708",
        "sidebar": "#1c0b0d",
        "sidebar_alpha": 0.62,
        "card": "#261013",
        "card_hover": "#35171b",
        "text": "#fff0f0",
        "muted": "#b88b8e",
        "accent": "#ff3b4e",
        "border": "#472024",
        "input_bg": "#190a0c",
        "btn_off": "#281114",
        "btn_off_hover": "#37181c",
        "btn_off_border": "#4c2227",
        "btn_on": "#ff3b4e",
        "btn_on_hover": "#e62c3f",
        "btn_on_border": "#ff8a96",
        "btn_on_text": "#220408",
        "glow": "#ff3b4e",
        "anim_colors": ["#ff3b4e", "#ff9f43", "#ff5e8a"],
        "festive": False,
    },
    "light_mint": {
        "name": "Светлая мятная",
        "dark_base": False,
        "bg": "#eef7f3",
        "sidebar": "#dff0e8",
        "sidebar_alpha": 0.72,
        "card": "#ffffff",
        "card_hover": "#e6f4ed",
        "text": "#10201a",
        "muted": "#5a7368",
        "accent": "#14b87a",
        "border": "#c2ded1",
        "input_bg": "#ffffff",
        "btn_off": "#d9ebe2",
        "btn_off_hover": "#cae3d8",
        "btn_off_border": "#a9cbbd",
        "btn_on": "#14b87a",
        "btn_on_hover": "#0fa36b",
        "btn_on_border": "#14b87a",
        "btn_on_text": "#ffffff",
        "glow": "#14b87a",
        "anim_colors": ["#14b87a", "#7ce3b8", "#ffd84d"],
        "festive": False,
    },
    "matrix": {
        "name": "Матрица",
        "dark_base": True,
        "bg": "#030803",
        "sidebar": "#071007",
        "sidebar_alpha": 0.62,
        "card": "#0b180b",
        "card_hover": "#112411",
        "text": "#dcffdc",
        "muted": "#6fa06f",
        "accent": "#00ff41",
        "border": "#163016",
        "input_bg": "#060e06",
        "btn_off": "#0c1a0c",
        "btn_off_hover": "#122612",
        "btn_off_border": "#1c3a1c",
        "btn_on": "#00ff41",
        "btn_on_hover": "#00e639",
        "btn_on_border": "#7dff9e",
        "btn_on_text": "#001a05",
        "glow": "#00ff41",
        "anim_colors": ["#00ff41", "#00c832", "#b4ff00"],
        "festive": False,
    },
}


def make_custom_theme(
    name: str,
    dark_base: bool,
    bg: str,
    sidebar: str,
    card: str,
    text: str,
    muted: str,
    accent: str,
    border: str,
    btn_on: str,
    btn_on_text: str,
    btn_off: str,
    anim1: str,
    anim2: str,
    glow: str | None = None,
    sidebar_alpha: float = 0.62,
) -> dict:
    base_light = "#ffffff"
    base_dark = "#000000"
    hover_mix_target = base_light if dark_base else base_dark

    card_hover = mix_hex(card, hover_mix_target, 0.08 if dark_base else 0.05)
    input_bg = mix_hex(bg, card, 0.55)
    btn_off_hover = mix_hex(btn_off, hover_mix_target, 0.1 if dark_base else 0.07)
    btn_off_border = mix_hex(btn_off, border, 0.55)
    btn_on_hover = mix_hex(btn_on, base_dark, 0.14)
    btn_on_border = mix_hex(btn_on, base_light, 0.28)

    anim_colors = [anim1, anim2]
    if accent.lower() not in {c.lower() for c in anim_colors}:
        anim_colors.append(accent)

    return {
        "name": name.strip() or "Моя тема",
        "dark_base": dark_base,
        "bg": bg,
        "sidebar": sidebar,
        "sidebar_alpha": float(sidebar_alpha),
        "card": card,
        "card_hover": card_hover,
        "text": text,
        "muted": muted,
        "accent": accent,
        "border": border,
        "input_bg": input_bg,
        "btn_off": btn_off,
        "btn_off_hover": btn_off_hover,
        "btn_off_border": btn_off_border,
        "btn_on": btn_on,
        "btn_on_hover": btn_on_hover,
        "btn_on_border": btn_on_border,
        "btn_on_text": btn_on_text,
        "glow": glow or btn_on,
        "anim_colors": anim_colors,
        "festive": False,
    }


def get_all_themes(custom_themes: dict | None = None) -> dict:
    merged = dict(THEMES)
    if custom_themes:
        for k, v in custom_themes.items():
            if isinstance(v, dict):
                merged[k] = v
    return merged


def get_theme(theme_key: str, config: dict | None = None) -> dict:
    custom = (config or {}).get("custom_themes", {})
    if theme_key in custom and isinstance(custom[theme_key], dict):
        return custom[theme_key]
    return THEMES.get(theme_key, THEMES["dark"])


def build_stylesheet_from_dict(t: dict) -> str:
    dark_base = t.get("dark_base", True)
    alpha = float(t.get("sidebar_alpha", 0.62 if dark_base else 0.72))
    sidebar_rgba = hex_to_rgba(t.get("sidebar", "#10151a"), alpha)
    card_rgba = "rgba(23, 30, 36, 0.72)" if dark_base else "rgba(255, 255, 255, 0.82)"
    hover_rgba = "rgba(255, 255, 255, 0.07)" if dark_base else "rgba(0, 0, 0, 0.05)"
    active_rgba = hex_to_rgba(t.get("accent", "#c6ff00"), 0.20 if dark_base else 0.12)
    sb_handle = hex_to_rgba(t.get("muted", "#8a96a0"), 0.45)
    sb_handle_hover = hex_to_rgba(t.get("accent", "#c6ff00"), 0.85)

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
    QScrollBar:vertical {{
        background: transparent;
        width: 6px;
        margin: 0px;
        border: none;
    }}
    QScrollBar::handle:vertical {{
        background: {sb_handle};
        border-radius: 3px;
        min-height: 30px;
        margin: 2px 0px 2px 0px;
        border: none;
    }}
    QScrollBar::handle:vertical:hover,
    QScrollBar::handle:vertical:pressed {{
        background: {sb_handle_hover};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px; width: 0px; border: none; background: transparent;
    }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
        background: transparent;
    }}
    QScrollBar:horizontal {{ height: 0px; background: transparent; border: none; }}
    QAbstractScrollArea::corner {{ background: transparent; border: none; }}
    QFrame#Sidebar {{
        background-color: {sidebar_rgba};
        border-right: 1px solid {t['border']};
    }}
    QLabel#SidebarTitle {{
        font-size: 15px;
        font-weight: 800;
        color: {t['text']};
    }}
    QLabel#SidebarBadge {{
        font-size: 11px; font-weight: 700;
        color: {t['btn_on_text']};
        background-color: {t['accent']};
        border-radius: 6px; padding: 2px 6px;
    }}
    QFrame#SidebarStat {{
        background-color: {card_rgba};
        border: 1px solid {t['border']};
        border-radius: 10px;
    }}
    QPushButton#NavBtn {{
        background-color: transparent;
        color: {t['text']};
        border: none; border-radius: 10px; padding: 0px;
    }}
    QPushButton#NavBtn:hover {{ background-color: {hover_rgba}; }}
    QPushButton#NavBtn[active="true"] {{ background-color: {active_rgba}; }}
    QFrame#Card {{
        background-color: {card_rgba};
        border: 1px solid {t['border']};
        border-radius: 12px;
    }}
    QFrame#DashboardCard {{
        background-color: {card_rgba};
        border: 1px solid {t['border']};
        border-radius: 16px;
    }}
    QLabel#ClockBig {{ font-size: 30px; font-weight: 800; color: {t['text']}; letter-spacing: 1px; }}
    QLabel#ClockDate {{ font-size: 12px; color: {t['muted']}; }}
    QLabel#DashStat {{ font-size: 12px; font-weight: 600; color: {t['text']}; }}
    QLabel#Muted {{ color: {t['muted']}; }}
    QPushButton {{
        background-color: {t['input_bg']};
        color: {t['text']};
        border: 1px solid {t['border']};
        border-radius: 8px; padding: 6px 14px; font-weight: 600;
    }}
    QPushButton:hover {{ background-color: {t['card_hover']}; }}
    QPushButton#QuickBtn {{
        background-color: {t['input_bg']};
        color: {t['text']};
        border: 1px solid {t['border']};
        border-radius: 10px; padding: 6px 12px; font-weight: 700; font-size: 12px;
    }}
    QPushButton#QuickBtn:hover {{
        border-color: {t['accent']};
        background-color: {t['card_hover']};
    }}
    QPushButton#Green {{
        background-color: {t['btn_on']}; color: {t['btn_on_text']};
        border: 1px solid {t['btn_on_border']};
    }}
    QPushButton#Green:hover {{ background-color: {t['btn_on_hover']}; }}
    QPushButton#Danger {{ background-color: #d93838; color: #ffffff; border: none; }}
    QPushButton#Danger:hover {{ background-color: #b82c2c; }}
    QPushButton:disabled {{ opacity: 0.65; }}
    QLineEdit, QComboBox {{
        background-color: {t['input_bg']}; color: {t['text']};
        border: 1px solid {t['border']}; border-radius: 10px; padding: 7px 12px;
    }}
    QLineEdit:focus, QComboBox:focus {{ border-color: {t['accent']}; }}
    QComboBox QAbstractItemView {{
        background-color: {t['card']}; color: {t['text']};
        border: 1px solid {t['border']};
        selection-background-color: {t['card_hover']}; outline: none;
    }}
    QLabel#Toast {{
        background-color: {t['card']}; color: {t['text']};
        border: 1px solid {t['accent']}; border-radius: 10px;
        padding: 10px 18px; font-weight: 600;
    }}
    QMenu {{
        background-color: {t['card']}; color: {t['text']};
        border: 1px solid {t['border']}; padding: 4px;
    }}
    QMenu::item:selected {{ background-color: {t['card_hover']}; border-radius: 4px; }}
    """


def build_stylesheet(theme_key: str, custom_themes: dict | None = None) -> str:
    t = get_theme(theme_key, {"custom_themes": custom_themes or {}})
    return build_stylesheet_from_dict(t)