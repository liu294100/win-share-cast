import logging
from concurrent.futures import ThreadPoolExecutor

from winsharecast.domain import Device, Discoverer, Protocol
from winsharecast.infrastructure.discovery import MdnsDiscoverer, SsdpDiscoverer
from winsharecast.infrastructure.network import local_ips

log = logging.getLogger(__name__)

MIRACAST_DEVICE = Device("Windows Cast (Miracast)", Protocol.MIRACAST, "local")


class DiscoveryService:
    def __init__(self, discoverers: list[Discoverer] | None = None):
        self.discoverers = discoverers or [SsdpDiscoverer(), MdnsDiscoverer()]

    def scan(self, timeout: float = 3.0, include_miracast: bool = True) -> list[Device]:
        mine = set(local_ips())
        devices: dict[str, Device] = {}
        with ThreadPoolExecutor(len(self.discoverers)) as pool:
            futures = [pool.submit(d.discover, timeout) for d in self.discoverers]
            for f in futures:
                try:
                    for dev in f.result():
                        if dev.address not in mine:          # hide this PC's own receivers
                            devices.setdefault(dev.key, dev)
                except Exception as e:
                    log.warning("discovery failed: %s", e)
        result = sorted(devices.values(), key=lambda d: (d.protocol.value, d.name.lower()))
        if include_miracast:
            result.append(MIRACAST_DEVICE)
        return result
