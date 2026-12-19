import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read_app_version() -> str:
    version_file = ROOT / "src" / "core" / "version.py"
    if not version_file.exists():
        return "1.0"
    spec = importlib.util.spec_from_file_location("openapps_version", version_file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return str(getattr(mod, "__version__", "1.0"))


def find_iscc() -> str | None:
    candidates = [shutil.which("iscc")]
    local_appdata = Path(os.getenv("LOCALAPPDATA", ""))
    program_files = Path(os.getenv("ProgramFiles", r"C:\Program Files"))
    program_files_x86 = Path(os.getenv("ProgramFiles(x86)", r"C:\Program Files (x86)"))

    for base in (local_appdata / "Programs", program_files, program_files_x86):
        if not base.exists():
            continue
        for version in ("Inno Setup 7", "Inno Setup 6", "Inno Setup 5"):
            candidates.append(str(base / version / "ISCC.exe"))
        for exe in base.glob("Inno Setup*/ISCC.exe"):
            candidates.append(str(exe))

    for c in candidates:
        if c and Path(c).exists():
            return c
    return None


def ensure_icon() -> Path:
    icon = ROOT / "src" / "resources" / "app.ico"
    if icon.exists():
        return icon

    sys.path.insert(0, str(ROOT / "src"))
    try:
        from PySide6.QtGui import QGuiApplication
        from core.icon_utils import _draw_fallback_icon

        app = QGuiApplication.instance() or QGuiApplication([])
        pm = _draw_fallback_icon(256)
        icon.parent.mkdir(parents=True, exist_ok=True)
        pm.save(str(icon), "ICO")
        png = icon.with_suffix(".png")
        pm.save(str(png), "PNG")
    except Exception as e:
        print(f"Не удалось создать app.ico автоматически: {e}")
    return icon


def main():
    version = read_app_version()
    print(f"Версия приложения: {version}")

    icon = ensure_icon()
    manifest = ROOT / "src" / "resources" / "app.manifest"

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--onedir",
        "--windowed",
        "--name", "OpenApps",
        "--add-data", f"{ROOT / 'src' / 'resources'};resources",
    ]
    if icon.exists():
        cmd += ["--icon", str(icon)]
    if manifest.exists():
        cmd += ["--manifest", str(manifest)]
    cmd.append(str(ROOT / "src" / "main.py"))

    subprocess.check_call(cmd, cwd=ROOT)
    dist_exe = ROOT / "dist" / "OpenApps" / "OpenApps.exe"
    print(f"Готово: {dist_exe}")

    iscc = find_iscc()
    iss = ROOT / "installer" / "OpenApps.iss"
    if iscc and iss.exists():
        print(f"Inno Setup найден: {iscc}")
        subprocess.check_call(
            [iscc, f"/DMyAppVersion={version}", str(iss)],
            cwd=ROOT,
        )
        print("Установщик собран: installer\\Output\\OpenAppsSetup.exe")
    else:
        print("Inno Setup не найден — пропускаю сборку установщика.")


if __name__ == "__main__":
    main()