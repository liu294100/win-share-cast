"""Chooses how to deliver a video / audio source to a receiver."""
from winsharecast.domain import MediaInfo, MediaKind, MediaPlan, MediaSource, Protocol
from winsharecast.infrastructure.media import MediaServer, probe
from winsharecast.infrastructure.media import profiles

HLS_MIME = "application/vnd.apple.mpegurl"
EXT_MIME = {
    ".mp4": "video/mp4", ".m4v": "video/mp4", ".mov": "video/quicktime", ".mkv": "video/x-matroska",
    ".webm": "video/webm", ".avi": "video/x-msvideo", ".ts": "video/mp2t", ".flv": "video/x-flv",
    ".wmv": "video/x-ms-wmv", ".mpg": "video/mpeg", ".m3u8": HLS_MIME,
    ".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".aac": "audio/aac", ".wav": "audio/wav", ".flac": "audio/flac",
    ".ogg": "audio/ogg",
}
AUDIO_EXT = {".mp3", ".m4a", ".aac", ".wav", ".flac"}
MP4_EXT = {".mp4", ".m4v", ".mov"}
APPLE_DIRECT_EXT = MP4_EXT | {".mp3", ".m4a", ".aac", ".wav"}
GOOD_AUDIO = (None, "aac", "mp3", "ac3", "eac3")


def mime_for(ext: str) -> str:
    return EXT_MIME.get(ext.lower(), "video/mp4")


def direct_ok(protocol: Protocol, source: MediaSource, info: MediaInfo) -> bool:
    ext = source.extension
    if ext in AUDIO_EXT:
        return True
    if ext in MP4_EXT:
        return info.vcodec in (None, "h264") and info.acodec in GOOD_AUDIO
    if ext == ".ts" and protocol is Protocol.DLNA:
        return info.vcodec in (None, "h264")
    if protocol is Protocol.CHROMECAST:
        if ext == ".webm":
            return True
        if ext == ".mkv":
            return info.vcodec in (None, "h264") and info.acodec in GOOD_AUDIO
    return False


def candidate_labels(protocol: Protocol, source: MediaSource, info: MediaInfo,
                     accepted: set[str] | None) -> list[str]:
    """Ordered list of delivery methods to try, best first."""
    is_hls = source.kind is MediaKind.HLS
    direct = (not is_hls) and direct_ok(protocol, source, info)
    labels: list[str] = []
    if protocol is Protocol.CHROMECAST:
        labels += ["direct-hls"] if is_hls else (["direct"] if direct else [])
        labels += ["fmp4"]
    elif protocol is Protocol.AIRPLAY:
        if is_hls:
            labels += ["direct-hls"]
        elif direct and source.extension in APPLE_DIRECT_EXT:
            labels += ["direct"]
        labels += ["hls"]
    else:   # DLNA
        if is_hls and accepted and HLS_MIME in accepted:
            labels += ["direct-hls"]
        elif direct and (accepted is None or mime_for(source.extension) in accepted):
            labels += ["direct"]
        labels += ["ts", "ts-transcode", "ps"]
    return list(dict.fromkeys(labels))


class MediaPlanner:
    def __init__(self, server: MediaServer):
        self.server = server

    def probe(self, source: MediaSource) -> MediaInfo:
        return probe(source)

    def build(self, label: str, source: MediaSource, info: MediaInfo) -> MediaPlan:
        live = info.duration is None
        mime = mime_for(source.extension)
        if label == "direct":
            url = source.uri if source.is_remote else self.server.add_file(source.uri, mime)
            return MediaPlan(url, mime, label, seekable=True, live=False)
        if label == "direct-hls":
            return MediaPlan(source.uri, HLS_MIME, label, seekable=not live, live=live)
        if label == "ts":
            url = self.server.add_transcode(source, profiles.ts_args(info), "video/mp2t", "ts")
            return MediaPlan(url, "video/mp2t", label, seekable=False, live=live)
        if label == "ts-transcode":
            url = self.server.add_transcode(source, profiles.ts_args(info, True), "video/mp2t", "ts")
            return MediaPlan(url, "video/mp2t", label, seekable=False, live=live)
        if label == "ps":
            url = self.server.add_transcode(source, profiles.ps_args(info), "video/mpeg", "mpg")
            return MediaPlan(url, "video/mpeg", label, seekable=False, live=live)
        if label == "fmp4":
            url = self.server.add_transcode(source, profiles.fmp4_args(info), "video/mp4", "mp4")
            return MediaPlan(url, "video/mp4", label, seekable=False, live=live)
        if label == "hls":
            url = self.server.add_hls(source, lambda d: profiles.hls_args(info, d))
            return MediaPlan(url, HLS_MIME, label, seekable=True, live=live)
        raise ValueError(label)
