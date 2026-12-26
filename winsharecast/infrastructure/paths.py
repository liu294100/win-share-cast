"""Runtime paths (works from source and from a PyInstaller build)."""
import os
import shutil
import sys
from pathlib import Path

from winsharecast import __app_name__

NO_WINDOW = 0x08000000 if os.name == "nt" else 0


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


def tool_path(*parts: str) -> Path | None:
    """Locate a bundled third-party tool (release: tools/, source checkout: vendor/)."""
    rel = Path(*parts)
    for base in (app_dir() / "tools", app_dir() / "vendor", resource_dir() / "tools", resource_dir() / "vendor"):
        cand = base / rel
        if cand.exists():
            return cand
    return None


def find_ffmpeg() -> str | None:
    p = tool_path("ffmpeg", "ffmpeg.exe") or tool_path("ffmpeg.exe")
    return str(p) if p else shutil.which("ffmpeg")


def find_ffprobe() -> str | None:
    p = tool_path("ffmpeg", "ffprobe.exe")
    if p:
        return str(p)
    ff = find_ffmpeg()
    if ff:
        sibling = Path(ff).with_name("ffprobe.exe")
        if sibling.is_file():
            return str(sibling)
    return shutil.which("ffprobe")


def find_mpv() -> str | None:
    p = tool_path("mpv", "mpv.exe")
    return str(p) if p else shutil.which("mpv")


def find_uxplay() -> Path | None:
    return tool_path("uxplay", "bin", "uxplay.exe")


def find_scrcpy() -> str | None:
    p = tool_path("scrcpy", "scrcpy.exe")
    if not p:
        base = tool_path("scrcpy")
        if base:
            found = next(base.rglob("scrcpy.exe"), None)
            p = found
    return str(p) if p else shutil.which("scrcpy")


def find_adb() -> str | None:
    sc = find_scrcpy()
    if sc:
        sibling = Path(sc).with_name("adb.exe")
        if sibling.is_file():
            return str(sibling)
    return shutil.which("adb")
