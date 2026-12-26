import socket


def local_ip() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def local_ips() -> list[str]:
    """All usable IPv4 addresses of this PC, the default-route one first."""
    ips = [local_ip()]
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ips.append(info[4][0])
    except OSError:
        pass
    out: list[str] = []
    for ip in ips:
        if ip not in out and not ip.startswith(("127.", "169.254.", "0.")):
            out.append(ip)
    return out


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
