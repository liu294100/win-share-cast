"""AirPlay streaming (Apple TV, macOS 12+ AirPlay Receiver) via pyatv."""
import asyncio
import json
import threading

from winsharecast.domain import Caster, Protocol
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

    def __init__(self, device):
        super().__init__(device)
        self._atv = None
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
            conf.set_credentials(pyatv.const.Protocol.AirPlay, cred)
        return conf

    async def _connect(self):
        import pyatv
        self._atv = await pyatv.connect(await self._config(), self._loop)

    def play(self, url):
        self._run(self._connect())
        # play_url blocks until playback ends, keep it in the background loop
        asyncio.run_coroutine_threadsafe(self._atv.stream.play_url(url), self._loop)

    def stop(self):
        if self._atv:
            self._atv.close()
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
