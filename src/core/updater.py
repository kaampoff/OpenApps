import json
import subprocess
import urllib.request
from pathlib import Path

from core.version import GITHUB_REPO, __version__


def _parse_version(v: str) -> tuple[int, ...]:
    parts = []
    for chunk in str(v).strip().lstrip("vV").split("."):
        num = ""
        for ch in chunk:
            if ch.isdigit():
                num += ch
            else:
                break
        parts.append(int(num) if num else 0)
    return tuple(parts) if parts else (0,)


def is_newer(remote: str, local: str) -> bool:
    return _parse_version(remote) > _parse_version(local)


def get_latest_release(timeout: float = 8.0) -> dict | None:
    if not GITHUB_REPO or "/" not in GITHUB_REPO:
        return None

    api_url = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
    req = urllib.request.Request(api_url, headers={"User-Agent": "OpenApps-Updater"})

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None

    remote_version = str(data.get("tag_name", "")).strip().lstrip("vV")
    notes = str(data.get("body", "")).strip()

    if not remote_version:
        return None

    download_url = ""
    for asset in data.get("assets", []):
        name = (asset.get("name") or "").lower()
        if name.endswith(".exe"):
            download_url = asset.get("browser_download_url") or ""
            break

    return {
        "version": remote_version,
        "url": download_url,
        "notes": notes,
    }


def check_for_update(timeout: float = 8.0) -> dict | None:
    latest = get_latest_release(timeout)
    if not latest:
        return None
    if not is_newer(latest["version"], __version__):
        return None
    if not latest.get("url"):
        return None
    return latest


def download_file(url: str, dest: Path, progress_cb=None, chunk_size: int = 65536):
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "OpenApps-Updater"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        total = int(resp.headers.get("Content-Length") or 0)
        downloaded = 0
        with open(dest, "wb") as f:
            while True:
                chunk = resp.read(chunk_size)
                if not chunk:
                    break
                f.write(chunk)
                downloaded += len(chunk)
                if progress_cb:
                    progress_cb(downloaded, total)


def run_installer(installer_path: Path):
    subprocess.Popen(
        [
            str(installer_path),
            "/VERYSILENT",
            "/SUPPRESSMSGBOXES",
            "/NORESTART",
            "/CLOSEAPPLICATIONS",
        ],
        close_fds=True,
    )