import os
import winreg
from pathlib import Path

try:
    import pythoncom
    import win32com.client
    HAS_WIN32COM = True
except Exception:
    HAS_WIN32COM = False

BAD_NAMES = {
    "unins000.exe", "unins001.exe", "update.exe", "updater.exe",
    "crashpad_handler.exe", "crashreporter.exe", "setup.exe", "install.exe",
    "vcredist.exe", "vc_redist.x64.exe", "vc_redist.x86.exe",
    "python.exe", "pythonw.exe", "node.exe", "msiexec.exe",
    "rundll32.exe", "cmd.exe", "powershell.exe", "conhost.exe",
}

BAD_PATH_PARTS = (
    "\\windows\\system32", "\\windows\\syswow64", "\\windows\\winsxs",
    "\\$windows.~bt", "\\windows\\installer", "\\temp\\", "\\node_modules\\",
)


def _is_valid_exe(path: Path) -> bool:
    if not path.exists() or not path.is_file():
        return False
    name = path.name.lower()
    if name in BAD_NAMES or name.startswith("unins"):
        return False
    p_low = str(path).lower()
    for bad in BAD_PATH_PARTS:
        if bad in p_low:
            return False
    return True


def _resolve_lnk(lnk_path: Path, shell=None) -> str | None:
    if HAS_WIN32COM and shell is not None:
        try:
            shortcut = shell.CreateShortcut(str(lnk_path))
            target = shortcut.Targetpath
            if target:
                return target
        except Exception:
            pass
    return None


def _scan_start_menu(shell) -> list[tuple[str, str]]:
    results = []
    if not HAS_WIN32COM:
        return results

    roots = [
        Path(os.getenv("ProgramData", r"C:\ProgramData")) / "Microsoft/Windows/Start Menu/Programs",
        Path(os.getenv("APPDATA", "")) / "Microsoft/Windows/Start Menu/Programs",
    ]

    for root in roots:
        if not root.exists():
            continue
        for dirpath, _, filenames in os.walk(root):
            depth = len(Path(dirpath).relative_to(root).parts)
            if depth > 3:
                continue
            for fname in filenames:
                if not fname.lower().endswith(".lnk"):
                    continue
                lnk = Path(dirpath) / fname
                target = _resolve_lnk(lnk, shell)
                if not target:
                    continue
                target_path = Path(target)
                if target_path.suffix.lower() != ".exe":
                    continue
                if not _is_valid_exe(target_path):
                    continue
                name = lnk.stem.strip()
                if not name:
                    continue
                results.append((name, str(target_path)))
    return results


def _scan_registry() -> list[tuple[str, str]]:
    results = []
    app_paths_roots = [
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths"),
        (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths"),
    ]

    for hive, subkey in app_paths_roots:
        try:
            with winreg.OpenKey(hive, subkey) as key:
                count = winreg.QueryInfoKey(key)[0]
                for i in range(count):
                    try:
                        name = winreg.EnumKey(key, i)
                        with winreg.OpenKey(key, name) as sub:
                            try:
                                val, _ = winreg.QueryValueEx(sub, "")
                            except FileNotFoundError:
                                continue
                            if not val:
                                continue
                            clean = val.strip().strip('"')
                            p = Path(clean)
                            if p.suffix.lower() == ".exe" and _is_valid_exe(p):
                                pretty = p.stem
                                if pretty.lower() in ("launcher", "app"):
                                    pretty = name.replace(".exe", "")
                                results.append((pretty, str(p)))
                    except OSError:
                        continue
        except OSError:
            continue

    uninstall_roots = [
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Uninstall"),
    ]

    for hive, subkey in uninstall_roots:
        try:
            with winreg.OpenKey(hive, subkey) as key:
                count = winreg.QueryInfoKey(key)[0]
                for i in range(count):
                    try:
                        sub_name = winreg.EnumKey(key, i)
                        with winreg.OpenKey(key, sub_name) as sub:
                            def get_val(vname):
                                try:
                                    return winreg.QueryValueEx(sub, vname)[0]
                                except FileNotFoundError:
                                    return None

                            display_name = get_val("DisplayName")
                            display_icon = get_val("DisplayIcon")
                            install_loc = get_val("InstallLocation")

                            if not display_name:
                                continue

                            exe_path = None
                            if display_icon:
                                icon_clean = str(display_icon).split(",")[0].strip().strip('"')
                                p_icon = Path(icon_clean)
                                if p_icon.suffix.lower() == ".exe" and _is_valid_exe(p_icon):
                                    exe_path = p_icon

                            if not exe_path and install_loc:
                                loc = Path(str(install_loc).strip().strip('"'))
                                if loc.exists():
                                    cand = loc / f"{display_name}.exe"
                                    if _is_valid_exe(cand):
                                        exe_path = cand

                            if exe_path:
                                results.append((str(display_name).strip(), str(exe_path)))
                    except OSError:
                        continue
        except OSError:
            continue

    return results


def _scan_dirs() -> list[tuple[str, str]]:
    results = []
    roots = []
    for env_name in ("LOCALAPPDATA", "PROGRAMFILES", "PROGRAMFILES(X86)"):
        val = os.getenv(env_name)
        if val:
            roots.append(Path(val))

    local_programs = Path(os.getenv("LOCALAPPDATA", "")) / "Programs"
    if local_programs.exists():
        roots.append(local_programs)

    for root in roots:
        if not root.exists():
            continue
        try:
            for entry in root.iterdir():
                if not entry.is_dir():
                    continue
                if entry.name.lower() in ("microsoft", "windows", "common files", "temp", "packages"):
                    continue
                base_name = entry.name.lower()
                # быстрый проход по папке приложения на 1-2 уровня вглубь
                found = _find_matching_exe(entry, base_name, max_depth=2)
                if found:
                    results.append((entry.name, str(found)))
        except OSError:
            continue
    return results


def _find_matching_exe(folder: Path, base_name: str, max_depth: int = 2) -> Path | None:
    best = None
    best_score = -1

    def walk(cur: Path, depth: int):
        nonlocal best, best_score
        if depth > max_depth:
            return
        try:
            children = list(cur.iterdir())
        except OSError:
            return

        for child in children:
            if child.is_dir():
                walk(child, depth + 1)
            elif child.suffix.lower() == ".exe" and _is_valid_exe(child):
                stem = child.stem.lower()
                score = 0
                if stem == base_name:
                    score = 3
                elif base_name in stem or stem in base_name:
                    score = 2
                elif depth == 0:
                    score = 1
                if score > best_score:
                    best_score = score
                    best = child

    walk(folder, 0)
    return best


def scan_installed_apps() -> list[dict]:
    pythoncom_ready = False
    shell = None

    if HAS_WIN32COM:
        try:
            pythoncom.CoInitialize()
            pythoncom_ready = True
            shell = win32com.client.Dispatch("WScript.Shell")
        except Exception:
            shell = None

    raw: list[tuple[str, str]] = []
    try:
        raw.extend(_scan_start_menu(shell))
        raw.extend(_scan_registry())
        raw.extend(_scan_dirs())
    finally:
        if pythoncom_ready:
            try:
                pythoncom.CoUninitialize()
            except Exception:
                pass

    seen_paths = set()
    apps = []

    for name, path_str in raw:
        p = Path(path_str)
        key = str(p).lower()
        if key in seen_paths:
            continue
        seen_paths.add(key)

        clean_name = name.strip()
        if not clean_name:
            clean_name = p.stem

        apps.append({
            "name": clean_name,
            "path": str(p),
            "process": p.name,
        })

    apps.sort(key=lambda a: a["name"].lower())
    return apps