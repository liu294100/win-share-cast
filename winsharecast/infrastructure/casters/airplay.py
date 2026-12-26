"""AirPlay streaming (Apple TV 4/4K/HD, HomePod, macOS 12+ AirPlay Receiver) via pyatv."""
import asyncio
import json
import threading
import time

from winsharecast.domain import Caster, PlaybackStatus, Protocol
from winsharecast.domain.errors import DeviceUnavailable
from winsharecast.domain.models import StreamFormat
from winsharecast.infrastructure.paths import config_dir

CRED_FILE = config_dir() / "airplay_credentials.json"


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
        self._atv = None
        self._error: str | None = None
        self._loop = asyncio.new_event_loop()
        threading.Thread(target=self._loop.run_forever, daemon=True).start()

    def _run(self, coro, timeout=30):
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

    async def _connect(self):
        import pyatv
        if self._atv is None:
            self._atv = await pyatv.connect(await self._config(), self._loop)

    def _start(self, url):
        self._error = None
        self._run(self._connect(), timeout=20)

        async def _go():
            try:
                await self._atv.stream.play_url(url)
            except Exception as e:      # reported through wait_playing()
                self._error = str(e)
        asyncio.run_coroutine_threadsafe(_go(), self._loop)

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
                if self.status().playing:
                    return True
            except Exception:
                pass
            time.sleep(0.7)
        return not self._error

    def pause(self):
        self._run(self._atv.remote_control.pause())

    def resume(self):
        self._run(self._atv.remote_control.play())

    def seek(self, seconds):
        self._run(self._atv.remote_control.set_position(int(seconds)))

    def set_volume(self, percent):
        self._run(self._atv.audio.set_volume(float(percent)))

    def status(self):
        p = self._run(self._atv.metadata.playing(), timeout=8)
        return PlaybackStatus(float(p.position or 0), float(p.total_time or 0),
                              str(p.device_state).endswith("Playing"), str(p.device_state))

    def stop(self):
        if self._atv:
            try:
                self._atv.close()
            finally:
                self._atv = None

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
        return self._run(_pair(), timeout=300)
