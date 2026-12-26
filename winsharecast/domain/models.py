"""Domain models. Pure data, no network or subprocess access."""
import os
from dataclasses import dataclass, field
from enum import Enum
from urllib.parse import unquote, urlparse


class Protocol(str, Enum):
    DLNA = "dlna"
    AIRPLAY = "airplay"
    CHROMECAST = "chromecast"
    MIRACAST = "miracast"


class StreamFormat(str, Enum):
    MPEGTS = "ts"
    HLS = "hls"
    NONE = "none"


class MediaKind(str, Enum):
    FILE = "file"
    URL = "url"
    HLS = "hls"


class ReceiverKind(str, Enum):
    AIRPLAY = "airplay"
    DLNA = "dlna"
    ANDROID = "android"
    MIRACAST = "miracast"


@dataclass(frozen=True)
class Device:
    name: str
    protocol: Protocol
    address: str
    extra: dict = field(default_factory=dict, compare=False, hash=False)

    @property
    def key(self) -> str:
        return f"{self.protocol.value}:{self.address}:{self.name}"

    def __str__(self) -> str:
        return f"[{self.protocol.value:<10}] {self.name}  ({self.address})"


QUALITY_BITRATE = {"smooth": "2M", "standard": "4M", "hd": "6M", "ultra": "10M"}


@dataclass
class CastOptions:
    fps: int = 30
    quality: str = "hd"
    audio_device: str | None = None
    max_width: int = 1920

    @property
    def bitrate(self) -> str:
        return QUALITY_BITRATE.get(self.quality, "6M")


@dataclass(frozen=True)
class MediaSource:
    """A local video file, an http(s) link or an m3u8 playlist."""
    uri: str

    @property
    def is_remote(self) -> bool:
        return "://" in self.uri

    @property
    def kind(self) -> MediaKind:
        if self.is_remote:
            return MediaKind.HLS if ".m3u8" in self.uri.lower() else MediaKind.URL
        return MediaKind.FILE

    @property
    def _path(self) -> str:
        return urlparse(self.uri).path if self.is_remote else self.uri

    @property
    def extension(self) -> str:
        return os.path.splitext(self._path)[1].lower()

    @property
    def title(self) -> str:
        return os.path.basename(unquote(self._path).rstrip("/\\")) or self.uri

    def exists(self) -> bool:
        return self.is_remote or os.path.isfile(self.uri)


@dataclass
class MediaInfo:
    duration: float | None = None
    container: str = ""
    vcodec: str | None = None
    acodec: str | None = None
    pix_fmt: str = ""
    width: int = 0
    height: int = 0


@dataclass
class MediaPlan:
    """What a receiver is told to play."""
    url: str
    mime: str
    label: str = "direct"
    seekable: bool = True
    live: bool = False


@dataclass
class PlaybackStatus:
    position: float = 0.0
    duration: float = 0.0
    playing: bool = False
    state: str = ""
