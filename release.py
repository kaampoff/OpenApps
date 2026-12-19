import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VERSION_FILE = ROOT / "src" / "core" / "version.py"
NOTES_FILE = ROOT / "RELEASE_NOTES.md"


def read_version() -> str:
    text = VERSION_FILE.read_text(encoding="utf-8")
    m = re.search(r'__version__\s*=\s*"([^"]+)"', text)
    if not m:
        raise RuntimeError("Не найдена строка __version__ в version.py")
    return m.group(1)


def write_version(new_version: str):
    text = VERSION_FILE.read_text(encoding="utf-8")
    text = re.sub(
        r'(__version__\s*=\s*)"[^"]+"',
        rf'\1"{new_version}"',
        text,
        count=1,
    )
    VERSION_FILE.write_text(text, encoding="utf-8")


def bump_version(current: str, kind: str = "minor") -> str:
    parts = [int(x) for x in current.strip().split(".")]
    if kind == "major":
        parts = [parts[0] + 1, 0]
    elif kind == "patch":
        if len(parts) == 1:
            parts = [parts[0], 0, 1]
        elif len(parts) == 2:
            parts = [parts[0], parts[1], 1]
        else:
            parts[2] += 1
    else:
        if len(parts) == 1:
            parts = [parts[0], 1]
        elif len(parts) == 2:
            parts[1] += 1
        else:
            parts = [parts[0], parts[1] + 1, 0]
    return ".".join(str(x) for x in parts)


def run(cmd: list[str], check: bool = True):
    print(">", " ".join(cmd))
    return subprocess.run(cmd, cwd=ROOT, check=check)


def get_notes(version: str) -> str:
    if NOTES_FILE.exists():
        text = NOTES_FILE.read_text(encoding="utf-8").strip()
        if text:
            return text
    return f"Обновление OpenApps {version}"


def tag_exists(tag: str) -> bool:
    gh = shutil.which("gh")
    if gh:
        res = subprocess.run(
            ["gh", "release", "view", tag],
            cwd=ROOT, capture_output=True, text=True,
        )
        if res.returncode == 0:
            return True
    res2 = subprocess.run(
        ["git", "rev-parse", "-q", "--verify", f"refs/tags/{tag}"],
        cwd=ROOT, capture_output=True, text=True,
    )
    return res2.returncode == 0


def main():
    kind = "minor"
    explicit = None

    for arg in sys.argv[1:]:
        if arg in ("major", "minor", "patch"):
            kind = arg
        elif re.match(r"^\d+(\.\d+)*$", arg):
            explicit = arg

    current = read_version()
    tag_current = f"v{current}"

    if explicit:
        new_version = explicit
    elif not tag_exists(tag_current):
        # Версия в файле уже новая и ещё не выпускалась — фиксируем её
        new_version = current
    else:
        new_version = bump_version(current, kind)

    print(f"Версия: {current} -> {new_version}")
    write_version(new_version)

    print("Сборка приложения и установщика...")
    run([sys.executable, "build.py"])

    installer = ROOT / "installer" / "Output" / "OpenAppsSetup.exe"
    if not installer.exists():
        raise SystemExit("Не найден installer/Output/OpenAppsSetup.exe — сборка не удалась")

    notes = get_notes(new_version)

    print("Коммит и пуш в git...")
    run(["git", "add", "."])
    run(["git", "commit", "-m", f"release v{new_version}"], check=False)
    run(["git", "push"])

    tag = f"v{new_version}"

    gh = shutil.which("gh")
    if not gh:
        print(f"\ngh не найден. Создай релиз вручную: https://github.com/kaampoff/OpenApps/releases/new (tag {tag})")
        return

    auth_check = subprocess.run(
        ["gh", "auth", "status"],
        cwd=ROOT, capture_output=True, text=True,
    )
    if auth_check.returncode != 0:
        print("\ngh не авторизован. Выполни: gh auth login")
        return

    existing = subprocess.run(
        ["gh", "release", "view", tag],
        cwd=ROOT, capture_output=True, text=True,
    )
    if existing.returncode == 0:
        print(f"Релиз {tag} уже существует, обновляю описание и установщик...")
        if NOTES_FILE.exists():
            subprocess.run(
                ["gh", "release", "edit", tag, "--title", new_version, "--notes-file", str(NOTES_FILE)],
                cwd=ROOT, check=True,
            )
        else:
            subprocess.run(
                ["gh", "release", "edit", tag, "--title", new_version, "--notes", notes],
                cwd=ROOT, check=True,
            )
        subprocess.run(
            ["gh", "release", "upload", tag, str(installer), "--clobber"],
            cwd=ROOT, check=True,
        )
    else:
        print(f"Создаю релиз {tag}...")
        cmd = [
            "gh", "release", "create", tag,
            str(installer),
            "--title", new_version,
        ]
        if NOTES_FILE.exists():
            cmd += ["--notes-file", str(NOTES_FILE)]
        else:
            cmd += ["--notes", notes]
        subprocess.run(cmd, cwd=ROOT, check=True)

    print(f"\nГотово! Релиз {tag} опубликован.")


if __name__ == "__main__":
    main()