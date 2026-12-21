"""DLNA MediaRenderer discovery via SSDP."""
import socket
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin

import requests

from winsharecast.domain import Device, Discoverer, Protocol

SSDP_ADDR = ("239.255.255.250", 1900)
SEARCH_TARGET = "urn:schemas-upnp-org:device:MediaRenderer:1"
NS = {"d": "urn:schemas-upnp-org:device-1-0"}


class SsdpDiscoverer(Discoverer):
    def discover(self, timeout: float = 3.0) -> list[Device]:
        locations = self._search(timeout)
        with ThreadPoolExecutor(8) as pool:
            return [d for d in pool.map(self._describe, locations) if d]

    @staticmethod
    def _search(timeout: float) -> set[str]:
        msg = ("M-SEARCH * HTTP/1.1\r\n"
               f"HOST: {SSDP_ADDR[0]}:{SSDP_ADDR[1]}\r\n"
               'MAN: "ssdp:discover"\r\nMX: 2\r\n'
               f"ST: {SEARCH_TARGET}\r\n\r\n").encode()
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
        sock.settimeout(0.4)
        locations: set[str] = set()
        try:
            for _ in range(2):
                sock.sendto(msg, SSDP_ADDR)
            end = time.time() + timeout
            while time.time() < end:
                try:
                    data, _ = sock.recvfrom(65507)
                except socket.timeout:
                    continue
                for line in data.decode(errors="ignore").split("\r\n"):
                    if line.lower().startswith("location:"):
                        locations.add(line.split(":", 1)[1].strip())
        finally:
            sock.close()
        return locations

    @staticmethod
    def _describe(location: str) -> Device | None:
        try:
            root = ET.fromstring(requests.get(location, timeout=3).content)
        except Exception:
            return None
        name = root.findtext(".//d:friendlyName", default="DLNA TV", namespaces=NS)
        base = root.findtext("d:URLBase", default=location, namespaces=NS)
        for svc in root.iterfind(".//d:service", NS):
            stype = svc.findtext("d:serviceType", default="", namespaces=NS)
            if "AVTransport" in stype:
                ctrl = urljoin(base, svc.findtext("d:controlURL", default="", namespaces=NS))
                host = location.split("/")[2].split(":")[0]
                return Device(name, Protocol.DLNA, host, {"control_url": ctrl, "service_type": stype})
        return None
