"""ffprobe wrapper."""
import json
import subprocess

from winsharecast.domain import MediaInfo, MediaSource
from winsharecast.infrastructure.paths import NO_WINDOW, find_ffprobe
from winsharecast.infrastructure.proxy import child_env

from .profiles import UA


def parse_probe(data: dict) -> MediaInfo:
    info = MediaInfo()
    fmt = data.get("format") or {}
    info.container = fmt.get("format_name", "")
    try:
        d = float(fmt.get("duration"))
        info.duration = d if d > 0 else None
    except (TypeError, ValueError):
        info.duration = None
    for st in data.get("streams", []):
        kind = st.get("codec_type")
        if kind == "video" and info.vcodec is None:
            info.vcodec = st.get("codec_name")
            info.pix_fmt = st.get("pix_fmt", "")
            info.width = int(st.get("width") or 0)
            info.height = int(st.get("height") or 0)
        elif kind == "audio" and info.acodec is None:
            info.acodec = st.get("codec_name")
    return info


def probe(source: MediaSource, timeout: float = 12) -> MediaInfo:
    exe = find_ffprobe()
    if not exe:
        return MediaInfo()
    cmd = [exe, "-v", "error", "-print_format", "json", "-show_format", "-show_streams"]
    if source.is_remote:
        cmd += ["-user_agent", UA]
    cmd.append(source.uri)
    try:
        res = subprocess.run(cmd, capture_output=True, timeout=timeout, creationflags=NO_WINDOW, env=child_env())
        return parse_probe(json.loads(res.stdout or b"{}"))
    except Exception:
        return MediaInfo()
