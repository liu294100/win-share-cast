import socket


import ipaddress

# Addresses that are never the LAN: VPN/TUN adapters (Clash/Mihomo 198.18/15, Tailscale 100.64/10),
# link-local, loopback, Hyper-V/WSL, Windows hotspot.
_NOT_LAN = [ipaddress.ip_network(n) for n in (
    "198.18.0.0/15", "100.64.0.0/10", "169.254.0.0/16", "127.0.0.0/8", "0.0.0.0/8",
    "172.29.176.0/20", "192.168.137.0/24")]


def is_lan(ip: str) -> bool:
    try:
        a = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return a.is_private and not any(a in n for n in _NOT_LAN)


def _route_ip(target: str) -> str | None:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect((target, 9))
        return s.getsockname()[0]
    except OSError:
        return None
    finally:
        s.close()


def ip_for(peer: str) -> str:
    """Local address a given LAN device should use to reach us (same subnet wins over a VPN route)."""
    try:
        p = ipaddress.ip_address(peer)
        for ip in local_ips():
            if ipaddress.ip_network(f"{ip}/24", strict=False) == ipaddress.ip_network(f"{p}/24", strict=False):
                return ip
    except ValueError:
        pass
    routed = _route_ip(peer)
    return routed if routed and is_lan(routed) else local_ip()


def local_ip() -> str:
    """Best LAN address of this PC, ignoring VPN/TUN adapters that take the default route."""
    routed = _route_ip("10.255.255.255")
    if routed and is_lan(routed):
        return routed
    candidates = [ip for ip in _all_ips() if is_lan(ip)]
    for prefix in ("192.168.", "10.", "172."):
        for ip in candidates:
            if ip.startswith(prefix):
                return ip
    return routed or "127.0.0.1"


def _all_ips() -> list[str]:
    ips = []
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            if info[4][0] not in ips:
                ips.append(info[4][0])
    except OSError:
        pass
    return ips


def local_ips() -> list[str]:
    """LAN IPv4 addresses of this PC, best one first (VPN/TUN/virtual adapters excluded)."""
    out = [local_ip()]
    for ip in _all_ips():
        if ip not in out and is_lan(ip):
            out.append(ip)
    return [ip for ip in out if is_lan(ip)] or out


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("", 0))
        return s.getsockname()[1]


def port_open(host: str, port: int, timeout: float = 1.0) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def public_network() -> bool:
    """True when Windows classifies the active LAN as a Public network (firewall blocks discovery)."""
    import subprocess
    from winsharecast.infrastructure.paths import NO_WINDOW
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command",
                              "(Get-NetConnectionProfile | Where-Object IPv4Connectivity -ne 'NoTraffic' | "
                              "Where-Object InterfaceAlias -notmatch 'Tailscale|ZeroTier|VPN|vEthernet' | "
                              "Select-Object -First 1).NetworkCategory"],
                             capture_output=True, text=True, timeout=5, creationflags=NO_WINDOW).stdout
        return out.strip().lower() == "public"
    except Exception:
        return False
