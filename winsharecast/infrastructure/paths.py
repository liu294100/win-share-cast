"""Runtime paths (works both from source and from a PyInstaller build)."""
import os
import shutil
import sys
from pathlib import Path

from winsharecast import __app_name__


def resource_dir() -> Path:
    base = getattr(sys, "_MEIPASS", None)
    return Path(base) if base else Path(__file__).resolve().parents[2]


def app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


def config_dir() -> Path:
    root = Path(os.environ.get("APPDATA") or Path.home())
    path = root / __app_name__
    path.mkdir(parents=True, exist_ok=True)
    return path


def find_ffmpeg() -> str | None:
    for cand in (app_dir() / "ffmpeg" / "ffmpeg.exe",
                 resource_dir() / "ffmpeg" / "ffmpeg.exe",
                 app_dir() / "vendor" / "ffmpeg" / "ffmpeg.exe"):
        if cand.is_file():
            return str(cand)
    return shutil.which("ffmpeg")
