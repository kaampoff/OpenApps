import math
import struct
import wave
from pathlib import Path

from core.config import APP_DIR

try:
    import winsound
    HAS_WINSOUND = True
except Exception:
    HAS_WINSOUND = False

SOUND_DIR = APP_DIR / "sounds"


def _write_wav(path: Path, freq: float, duration: float, volume: float, sweep: float = 0.0, noise: float = 0.0):
    sample_rate = 22050
    n = int(sample_rate * duration)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sample_rate)
        frames = bytearray()
        for i in range(n):
            t = i / sample_rate
            f = freq + sweep * (i / max(1, n))
            val = math.sin(2 * math.pi * f * t)
            if noise > 0:
                val = (1.0 - noise) * val + noise * math.sin(2 * math.pi * (f * 3.7) * t)
            env = min(1.0, i / (sample_rate * 0.006)) * min(1.0, (n - i) / (sample_rate * 0.035))
            sample = int(val * env * volume * 32767)
            sample = max(-32768, min(32767, sample))
            frames += struct.pack("<h", sample)
        w.writeframes(frames)


SOUND_SPECS = {
    "click": (1050.0, 0.038, 0.5, 0.0, 0.35),
    "toggle_on": (640.0, 0.08, 0.55, 480.0, 0.12),
    "toggle_off": (860.0, 0.08, 0.55, -400.0, 0.12),
    "error": (240.0, 0.14, 0.6, -70.0, 0.45),
    "success": (760.0, 0.1, 0.5, 320.0, 0.06),
}


def _get_sound_path(name: str, volume_0_100: int) -> Path:
    step = max(1, min(10, int(round(volume_0_100 / 10.0))))
    freq, dur, vol, sweep, noise = SOUND_SPECS.get(name, SOUND_SPECS["click"])
    scaled_vol = vol * (step / 10.0)
    p = SOUND_DIR / f"{name}_v{step}.wav"
    if not p.exists():
        _write_wav(p, freq, dur, scaled_vol, sweep, noise)
    return p


def play_ui_sound(kind: str, enabled: bool = True, volume: int = 70) -> None:
    if not enabled or volume <= 0 or not HAS_WINSOUND:
        return
    try:
        p = _get_sound_path(kind, int(volume))
        if p.exists():
            winsound.PlaySound(
                str(p),
                winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT,
            )
    except Exception:
        pass