"""Google Cast (Chromecast / Android TV)."""
from winsharecast.domain import Caster, Protocol
from winsharecast.domain.errors import DeviceUnavailable
from winsharecast.domain.models import StreamFormat


class ChromecastCaster(Caster):
    protocol = Protocol.CHROMECAST
    stream_format = StreamFormat.HLS

    def __init__(self, device):
        super().__init__(device)
        self._cast = self._browser = None

    def play(self, url):
        import pychromecast
        casts, self._browser = pychromecast.get_chromecasts(known_hosts=[self.device.address], timeout=8)
        casts = [c for c in casts if c.cast_info.host == self.device.address] or casts
        if not casts:
            raise DeviceUnavailable("Cast device not reachable")
        self._cast = casts[0]
        self._cast.wait()
        mc = self._cast.media_controller
        mc.play_media(url, "application/x-mpegURL", title="WinShareCast", stream_type="LIVE")
        mc.block_until_active(timeout=15)

    def stop(self):
        try:
            if self._cast:
                self._cast.quit_app()
        finally:
            if self._browser:
                self._browser.stop_discovery()
