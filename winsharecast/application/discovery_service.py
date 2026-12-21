import logging
from concurrent.futures import ThreadPoolExecutor

from winsharecast.domain import Device, Discoverer, Protocol
from winsharecast.infrastructure.discovery import MdnsDiscoverer, SsdpDiscoverer

log = logging.getLogger(__name__)

MIRACAST_DEVICE = Device("Windows Cast (Miracast)", Protocol.MIRACAST, "local")


class DiscoveryService:
    def __init__(self, discoverers: list[Discoverer] | None = None):
        self.discoverers = discoverers or [SsdpDiscoverer(), MdnsDiscoverer()]

    def scan(self, timeout: float = 3.0, include_miracast: bool = True) -> list[Device]:
        devices: dict[str, Device] = {}
        with ThreadPoolExecutor(len(self.discoverers)) as pool:
            futures = [pool.submit(d.discover, timeout) for d in self.discoverers]
            for f in futures:
                try:
                    for dev in f.result():
                        devices.setdefault(dev.key, dev)
                except Exception as e:
                    log.warning("discovery failed: %s", e)
        result = sorted(devices.values(), key=lambda d: (d.protocol.value, d.name.lower()))
        if include_miracast:
            result.append(MIRACAST_DEVICE)
        return result
