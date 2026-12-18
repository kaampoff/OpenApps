import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    icon = ROOT / "src" / "resources" / "app.ico"
    manifest = ROOT / "src" / "resources" / "app.manifest"

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--onefile",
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
    dist_exe = ROOT / "dist" / "OpenApps.exe"
    print(f"Готово: {dist_exe}")

    iscc_candidates = [
        shutil.which("iscc"),
        r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
        r"C:\Program Files\Inno Setup 6\ISCC.exe",
    ]
    iscc = next((c for c in iscc_candidates if c and Path(c).exists()), None)
    iss = ROOT / "installer" / "OpenApps.iss"
    if iscc and iss.exists():
        subprocess.check_call([iscc, str(iss)], cwd=ROOT)
        print("Установщик собран: installer\\Output\\OpenAppsSetup.exe")
    else:
        print("Inno Setup не найден — пропускаю сборку установщика.")


if __name__ == "__main__":
    main()