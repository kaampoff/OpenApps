from PySide6.QtCore import QAbstractNativeEventFilter, QObject, Signal

try:
    import win32gui
    HAS_WIN32 = True
except Exception:
    HAS_WIN32 = False

MOD_MAP = {"ctrl": 0x0002, "control": 0x0002, "alt": 0x0001, "shift": 0x0004, "win": 0x0008, "super": 0x0008}


def parse_hotkey(text: str):
    if not text:
        return None
    parts = [p.strip().lower() for p in text.replace("+", " ").split() if p.strip()]
    if not parts:
        return None
    mod = 0x4000
    key = parts[-1]
    for p in parts[:-1]:
        if p in MOD_MAP:
            mod |= MOD_MAP[p]
        else:
            return None
    if len(key) == 1 and key.isalnum():
        vk = ord(key.upper())
    elif key.startswith("f") and key[1:].isdigit() and 1 <= int(key[1:]) <= 12:
        vk = 0x70 + int(key[1:]) - 1
    else:
        special = {
            "space": 0x20, "enter": 0x0D, "tab": 0x09, "esc": 0x1B,
            "backspace": 0x08, "insert": 0x2D, "delete": 0x2E,
            "home": 0x24, "end": 0x23, "pgup": 0x21, "pgdn": 0x22,
            "up": 0x26, "down": 0x28, "left": 0x25, "right": 0x27,
        }
        vk = special.get(key)
        if not vk:
            return None
    return mod, vk


class _EventFilter(QAbstractNativeEventFilter):
    def __init__(self, callback):
        super().__init__()
        self.callback = callback

    def nativeEventFilter(self, eventType, message):
        if HAS_WIN32 and eventType == b"windows_generic_MSG":
            try:
                from ctypes import wintypes
                msg = wintypes.MSG.from_address(int(message))
                if msg.message == 0x0312:
                    self.callback(int(msg.wParam))
            except Exception:
                pass
        return False, 0


class HotkeyManager(QObject):
    triggered = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._ids = {}
        self._next_id = 1
        self._hwnd = None
        self._filter = _EventFilter(self._on_hotkey)
        self._installed = False

    def attach(self, widget):
        from PySide6.QtWidgets import QApplication
        self._hwnd = int(widget.winId())
        if not self._installed:
            QApplication.instance().installNativeEventFilter(self._filter)
            self._installed = True

    def _on_hotkey(self, hotkey_id):
        target = self._ids.get(hotkey_id)
        if target:
            self.triggered.emit(target)

    def clear(self):
        if HAS_WIN32 and self._hwnd:
            for hk_id in list(self._ids.keys()):
                try:
                    win32gui.UnregisterHotKey(self._hwnd, hk_id)
                except Exception:
                    pass
        self._ids.clear()

    def register_all(self, bindings):
        self.clear()
        if not HAS_WIN32 or not self._hwnd:
            return
        for hotkey_str, app_id in bindings.items():
            parsed = parse_hotkey(hotkey_str)
            if not parsed:
                continue
            mod, vk = parsed
            hk_id = self._next_id
            self._next_id += 1
            try:
                win32gui.RegisterHotKey(self._hwnd, hk_id, mod, vk)
                self._ids[hk_id] = app_id
            except Exception:
                continue