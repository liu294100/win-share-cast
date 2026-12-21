"""AirPlay (Apple TV / Mac) and Google Cast discovery via mDNS."""
import time

from winsharecast.domain import Device, Discoverer, Protocol

SERVICES = {"_airplay._tcp.local.": Protocol.AIRPLAY,
            "_googlecast._tcp.local.": Protocol.CHROMECAST}


class MdnsDiscoverer(Discoverer):
    def discover(self, timeout: float = 3.0) -> list[Device]:
        from zeroconf import ServiceBrowser, Zeroconf

        found: dict[str, Device] = {}

        class _Listener:
            def __init__(self, protocol):
                self.protocol = protocol

            def add_service(self, zc, type_, name):
                info = zc.get_service_info(type_, name, 2000)
                if not info or not info.parsed_addresses():
                    return
                props = {k.decode(): (v.decode(errors="ignore") if v else "")
                         for k, v in info.properties.items()}
                label = props.get("fn") or name.replace("." + type_, "").split("@")[-1]
                addr = info.parsed_addresses()[0]
                found[f"{self.protocol.value}:{addr}"] = Device(
                    label, self.protocol, addr, {"port": info.port, "props": props})

            update_service = add_service

            def remove_service(self, *args):
                pass

        zc = Zeroconf()
        try:
            for svc, proto in SERVICES.items():
                ServiceBrowser(zc, svc, _Listener(proto))
            time.sleep(timeout)
        finally:
            zc.close()
        return list(found.values())
