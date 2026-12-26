"""Abstract ports implemented by the infrastructure layer."""
from abc import ABC, abstractmethod

from .errors import UnsupportedFeature
from .models import Device, MediaPlan, PlaybackStatus, Protocol, ReceiverKind, StreamFormat


class Discoverer(ABC):
    """Finds receivers on the local network."""

    @abstractmethod
    def discover(self, timeout: float) -> list[Device]: ...


class Caster(ABC):
    """Controls a remote receiver (TV, Apple TV, Chromecast...)."""

    protocol: Protocol
    stream_format: StreamFormat = StreamFormat.HLS
    supports_media: bool = False

    def __init__(self, device: Device):
        self.device = device

    # --- live screen mirroring -------------------------------------------
    @abstractmethod
    def play(self, url: str | None) -> None: ...

    @abstractmethod
    def stop(self) -> None: ...

    # --- video / audio casting (optional) ----------------------------------
    def accepted_mimes(self) -> set[str] | None:
        """MIME types the receiver says it can play, None if unknown."""
        return None

    def play_media(self, plan: MediaPlan, title: str) -> None:
        raise UnsupportedFeature("media")

    def wait_playing(self, timeout: float) -> bool:
        return True

    def pause(self) -> None:
        raise UnsupportedFeature("pause")

    def resume(self) -> None:
        raise UnsupportedFeature("resume")

    def seek(self, seconds: float) -> None:
        raise UnsupportedFeature("seek")

    def set_volume(self, percent: int) -> None:
        raise UnsupportedFeature("volume")

    def status(self) -> PlaybackStatus:
        raise UnsupportedFeature("status")


class Receiver(ABC):
    """Receives casts from phones / other computers."""

    kind: ReceiverKind
    one_shot: bool = False      # True: can only be "opened", not tracked/stopped

    @property
    @abstractmethod
    def running(self) -> bool: ...

    @abstractmethod
    def start(self, name: str) -> None: ...

    @abstractmethod
    def stop(self) -> None: ...
