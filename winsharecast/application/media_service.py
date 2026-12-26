"""Use case: cast a video / audio / m3u8 source to a receiver."""
import logging
import threading

from winsharecast.domain import Device, MediaSource
from winsharecast.domain.errors import InvalidSource, MediaPlaybackFailed, UnsupportedFeature, WinShareCastError
from winsharecast.domain.models import PlaybackStatus
from winsharecast.infrastructure.media import MediaServer

from .media_planner import MediaPlanner, candidate_labels, restart_label
from .registry import caster_for

log = logging.getLogger(__name__)


def normalize_source(text: str) -> MediaSource:
    text = text.strip().strip('"')
    if not text:
        raise InvalidSource("empty")
    src = MediaSource(text)
    if not src.exists():
        raise InvalidSource(text)
    return src


class MediaSession:
    def __init__(self, device: Device, source: MediaSource, on_progress=None, server: MediaServer | None = None):
        self.device, self.source = device, source
        self.caster = caster_for(device)
        if not self.caster.supports_media:
            raise UnsupportedFeature("media")
        self.server = server or MediaServer(device.address if device.address[:1].isdigit() else None)
        self.planner = MediaPlanner(self.server)
        self.on_progress = on_progress or (lambda label: None)
        self.plan = None
        self.info = None
        self._lock = threading.Lock()

    def start(self) -> None:
        self.info = self.planner.probe(self.source)
        accepted = self.caster.accepted_mimes()
        labels = candidate_labels(self.device.protocol, self.source, self.info, accepted)
        last: Exception | None = None
        for label in labels:
            self.on_progress(label)
            try:
                self.plan = self.planner.build(label, self.source, self.info)
                self.caster.play_media(self.plan, self.source.title)
                if self.caster.wait_playing(10):
                    return
                last = MediaPlaybackFailed(label)
            except Exception as e:
                log.info("method %s failed: %s", label, e)
                last = e
            self._reset()
        self.stop()
        if isinstance(last, WinShareCastError):
            raise last
        raise MediaPlaybackFailed(str(last or "no method"))

    def _reset(self) -> None:
        try:
            self.caster.stop()
        except Exception:
            pass
        self.server.clear()

    # --- controls -------------------------------------------------------
    @property
    def duration(self) -> float:
        return float((self.plan and self.plan.duration) or (self.info and self.info.duration) or 0)

    @property
    def seekable(self) -> bool:
        return bool(self.plan and self.plan.seekable and self.duration > 0)

    def pause(self):
        self.caster.pause()

    def resume(self):
        self.caster.resume()

    def seek(self, seconds: float) -> None:
        if not self.seekable:
            raise UnsupportedFeature("seek")
        seconds = max(0.0, min(float(seconds), self.duration - 1))
        with self._lock:
            if self.plan.native_seek:
                try:
                    self.caster.seek(seconds)
                    return
                except Exception as e:          # receiver refused (e.g. DLNA error 710): restart instead
                    log.info("native seek failed (%s), restarting at %.1fs", e, seconds)
            self._restart_at(seconds)

    def skip(self, delta: float) -> None:
        self.seek(self.status().position + delta)

    def _restart_at(self, seconds: float) -> None:
        label = restart_label(self.device.protocol, self.plan.label)
        try:
            self.caster.stop()
        except Exception:
            pass
        self.server.clear()
        self.plan = self.planner.build(label, self.source, self.info, start=seconds)
        self.caster.play_media(self.plan, self.source.title)
        self.caster.wait_playing(10)

    def set_volume(self, percent: int):
        self.caster.set_volume(percent)

    def status(self) -> PlaybackStatus:
        st = self.caster.status()
        if self.plan and not self.plan.native_seek:
            st.position += self.plan.offset
        if self.duration:
            st.duration = self.duration
            st.position = min(st.position, self.duration)
        return st

    def stop(self) -> None:
        try:
            self.caster.stop()
        finally:
            self.server.stop()


class MediaService:
    """Keeps at most one active media session."""

    def __init__(self):
        self.current: MediaSession | None = None

    def start(self, device: Device, source_text: str, on_progress=None) -> MediaSession:
        self.stop()
        session = MediaSession(device, normalize_source(source_text), on_progress)
        session.start()
        self.current = session
        return session

    def stop(self) -> None:
        if self.current:
            s, self.current = self.current, None
            s.stop()
