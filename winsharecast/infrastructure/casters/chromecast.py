"""Google Cast (Chromecast / Android TV / TVs with Chromecast built-in)."""
import time

from winsharecast.domain import Caster, PlaybackStatus, Protocol
from winsharecast.domain.errors import DeviceUnavailable
from winsharecast.domain.models import StreamFormat


class ChromecastCaster(Caster):
    protocol = Protocol.CHROMECAST
    stream_format = StreamFormat.HLS
    supports_media = True

    def __init__(self, device):
        super().__init__(device)
        self._cast = self._browser = None

    def _connect(self):
        if self._cast:
            return self._cast
        import pychromecast
        casts, self._browser = pychromecast.get_chromecasts(known_hosts=[self.device.address], timeout=8)
        casts = [c for c in casts if c.cast_info.host == self.device.address] or casts
        if not casts:
            raise DeviceUnavailable("Cast device not reachable")
        self._cast = casts[0]
        self._cast.wait()
        return self._cast

    def play(self, url):
        mc = self._connect().media_controller
        mc.play_media(url, "application/x-mpegURL", title="WinShareCast", stream_type="LIVE")
        mc.block_until_active(timeout=15)

    def play_media(self, plan, title):
        mc = self._connect().media_controller
        mc.play_media(plan.url, plan.mime, title=title, stream_type="LIVE" if plan.live else "BUFFERED")
        mc.block_until_active(timeout=15)

    def wait_playing(self, timeout):
        mc = self._connect().media_controller
        end = time.time() + timeout
        while time.time() < end:
            if mc.status.player_state in ("PLAYING", "BUFFERING"):
                return True
            if mc.status.player_state == "IDLE" and mc.status.idle_reason in ("ERROR", "CANCELLED"):
                return False
            time.sleep(0.5)
        return False

    def pause(self):
        self._connect().media_controller.pause()

    def resume(self):
        self._connect().media_controller.play()

    def seek(self, seconds):
        self._connect().media_controller.seek(seconds)

    def set_volume(self, percent):
        self._connect().set_volume(percent / 100)

    def status(self):
        s = self._connect().media_controller.status
        return PlaybackStatus(s.current_time or 0, s.duration or 0, s.player_is_playing, s.player_state)

    def stop(self):
        try:
            if self._cast:
                self._cast.quit_app()
        finally:
            if self._browser:
                self._browser.stop_discovery()
            self._cast = self._browser = None
