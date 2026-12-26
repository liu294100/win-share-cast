
"""AirPlay casting.

Two engines:
* classic HTTP AirPlay (`airplay_legacy`) - works with TV boxes such as 电视果, Android TV
  "AirPlay" receivers, Apple TV 2/3 and many smart TVs. Tried first because it needs no pairing.
* pyatv - for modern Apple TV / HomePod / macOS receivers that require pairing (HTTP 403/401
  on the classic endpoints).
"""
import asyncio
import json
import threading
import time

from winsharecast.domain import Caster, PlaybackStatus, Protocol
from winsharecast.domain.errors import DeviceUnavailable
from winsharecast.domain.models import StreamFormat
from winsharecast.infrastructure.paths import config_dir

from .airplay_legacy import LegacyAirPlaySession

CRED_FILE = config_dir() / "airplay_credentials.json"
DEFAULT_PORT = 7000


def _load() -> dict:
    try:
        return json.loads(CRED_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save(identifier: str, credentials: str) -> None:
    data = _load()
    data[identifier] = credentials
    CRED_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


class AirPlayCaster(Caster):
    protocol = Protocol.AIRPLAY
    stream_format = StreamFormat.HLS
    supports_media = True

    def __init__(self, device):
        super().__init__(device)
        self._legacy: LegacyAirPlaySession | None = None
        self._atv = None
        self._error: str | None = None
        self._loop = None
        self._started = 0.0

    # ------------------------------------------------------------ engine selection
    @property
    def port(self) -> int:
        return int(self.device.extra.get("port") or DEFAULT_PORT)

    def _legacy_session(self) -> LegacyAirPlaySession:
        if self._legacy is None:
            self._legacy = LegacyAirPlaySession(self.device.address, self.port)
        return self._legacy

    def _start(self, url: str) -> None:
        self._error = None
        self._started = time.time()
        try:
            self._legacy_session().play(url)
            return
        except DeviceUnavailable as e:
            legacy_error = str(e)
            self._legacy = None
        try:                                    # modern Apple TV: fall back to pyatv
            self._pyatv_play(url)
        except Exception as e:
            raise DeviceUnavailable(f"{legacy_error}; pyatv: {e}") from e

    def play(self, url):
        self._start(url)

    def play_media(self, plan, title):
        self._start(plan.url)

    def wait_playing(self, timeout):
        end = time.time() + timeout
        while time.time() < end:
            if self._error:
                return False
            try:
                st = self.status()
                if st.duration > 0 or st.position > 0 or st.playing:
                    return True
            except Exception:
                pass
            time.sleep(0.8)
        # live streams on legacy boxes may never report a duration; accept if no error came back
        return self._legacy is not None and not self._error

    # ------------------------------------------------------------ controls
    def pause(self):
        if self._legacy:
            return self._legacy.rate(0.0)
        self._pyrun(self._atv.remote_control.pause())

    def resume(self):
        if self._legacy:
            return self._legacy.rate(1.0)
        self._pyrun(self._atv.remote_control.play())

    def seek(self, seconds):
        if self._legacy:
            return self._legacy.seek(seconds)
        self._pyrun(self._atv.remote_control.set_position(int(seconds)))

    def set_volume(self, percent):
        if self._legacy:
            return self._legacy.volume(percent / 100)
        self._pyrun(self._atv.audio.set_volume(float(percent)))

    def status(self):
        if self._legacy:
            return self._legacy.status()
        p = self._pyrun(self._atv.metadata.playing(), timeout=8)
        return PlaybackStatus(float(p.position or 0), float(p.total_time or 0),
                              str(p.device_state).endswith("Playing"), str(p.device_state))

    def stop(self):
        if self._legacy:
            self._legacy.stop()
            self._legacy = None
        if self._atv:
            try:
                self._atv.close()
            finally:
                self._atv = None

    # ------------------------------------------------------------ pyatv (modern Apple TV)
    def _ensure_loop(self):
        if self._loop is None:
            self._loop = asyncio.new_event_loop()
            threading.Thread(target=self._loop.run_forever, daemon=True).start()

    def _pyrun(self, coro, timeout=30):
        self._ensure_loop()
        return asyncio.run_coroutine_threadsafe(coro, self._loop).result(timeout)

    async def _config(self):
        import pyatv
        confs = await pyatv.scan(self._loop, hosts=[self.device.address], timeout=5)
        if not confs:
            raise DeviceUnavailable("AirPlay device not found")
        conf = confs[0]
        cred = _load().get(conf.identifier)
        if cred:
            for proto in (pyatv.const.Protocol.AirPlay, pyatv.const.Protocol.Companion):
                conf.set_credentials(proto, cred)
        return conf

    def _pyatv_play(self, url):
        import pyatv

        async def _connect():
            if self._atv is None:
                self._atv = await pyatv.connect(await self._config(), self._loop)

        self._pyrun(_connect(), timeout=20)

        async def _go():
            try:
                await self._atv.stream.play_url(url)
            except Exception as e:      # reported through wait_playing()
                self._error = str(e)
        asyncio.run_coroutine_threadsafe(_go(), self._loop)

    def pair(self, pin_provider) -> bool:
        """pin_provider: callable returning the PIN shown on the device."""
        async def _pair():
            import pyatv
            conf = await self._config()
            pairing = await pyatv.pair(conf, pyatv.const.Protocol.AirPlay, self._loop)
            await pairing.begin()
            if pairing.device_provides_pin:
                pin = await self._loop.run_in_executor(None, pin_provider)
                pairing.pin(int(pin))
            await pairing.finish()
            ok = pairing.has_paired
            if ok:
                _save(conf.identifier, pairing.service.credentials)
            await pairing.close()
            return ok
        return self._pyrun(_pair(), timeout=300)
