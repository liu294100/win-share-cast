"""Abstract ports implemented by the infrastructure layer."""
from abc import ABC, abstractmethod

from .models import Device, Protocol, StreamFormat


class Discoverer(ABC):
    """Finds receivers on the local network."""

    @abstractmethod
    def discover(self, timeout: float) -> list[Device]: ...


class Caster(ABC):
    """Tells a receiver to play a stream URL."""

    protocol: Protocol
    stream_format: StreamFormat = StreamFormat.HLS

    def __init__(self, device: Device):
        self.device = device

    @abstractmethod
    def play(self, url: str | None) -> None: ...

    @abstractmethod
    def stop(self) -> None: ...
