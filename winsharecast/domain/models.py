"""Domain models. Pure data, no I/O."""
from dataclasses import dataclass, field
from enum import Enum


class Protocol(str, Enum):
    DLNA = "dlna"
    AIRPLAY = "airplay"
    CHROMECAST = "chromecast"
    MIRACAST = "miracast"


class StreamFormat(str, Enum):
    MPEGTS = "ts"
    HLS = "hls"
    NONE = "none"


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
