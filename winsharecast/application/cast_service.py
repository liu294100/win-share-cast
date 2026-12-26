"""Use case: cast the screen to a device."""
from winsharecast.domain import CastOptions, Device
from winsharecast.domain.models import StreamFormat
from winsharecast.infrastructure.display import resolve_region
from winsharecast.infrastructure.streaming import ScreenStreamer

from .registry import caster_for


class CastSession:
    def __init__(self, device: Device, opts: CastOptions):
        self.device, self.opts = device, opts
        if opts.region is None:
            opts.region = resolve_region(opts.monitor)
        self.caster = caster_for(device)
        fmt = self.caster.stream_format
        peer = device.address if device.address[:1].isdigit() else None
        self.streamer = ScreenStreamer(fmt, opts, peer) if fmt is not StreamFormat.NONE else None
        self.url: str | None = None

    def start(self) -> None:
        self.url = self.streamer.start() if self.streamer else None
        try:
            self.caster.play(self.url)
        except Exception:
            self.stop()
            raise

    def set_volume(self, percent: int) -> None:
        if self.streamer:
            self.streamer.set_volume(percent)

    def stop(self) -> None:
        try:
            self.caster.stop()
        finally:
            if self.streamer:
                self.streamer.stop()


class CastService:
    """Keeps at most one active session."""

    def __init__(self):
        self.current: CastSession | None = None

    def start(self, device: Device, opts: CastOptions) -> CastSession:
        self.stop()
        session = CastSession(device, opts)
        session.start()
        self.current = session
        return session

    def stop(self) -> None:
        if self.current:
            session, self.current = self.current, None
            session.stop()
