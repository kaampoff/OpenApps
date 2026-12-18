import json
import subprocess
import urllib.request
from pathlib import Path

from core.version import UPDATE_URL, __version__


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


def check_for_update(timeout: float = 6.0) -> dict | None:
    if not UPDATE_URL:
        return None
    try:
        with urllib.request.urlopen(UPDATE_URL, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None

    remote_version = str(data.get("version", "")).strip()
    url = str(data.get("url", "")).strip()
    if not remote_version or not url:
        return None
    if not is_newer(remote_version, __version__):
        return None

    return {
        "version": remote_version,
        "url": url,
        "notes": str(data.get("notes", "")).strip(),
    }


def download_file(url: str, dest: Path, progress_cb=None, chunk_size: int = 65536):
    dest.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=30) as resp:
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