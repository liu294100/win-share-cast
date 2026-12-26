"""Apple Bonjour (mDNSResponder) service helpers.

iPhone mirroring is advertised through Bonjour. Old Bonjour builds (3.0.x, shipped with
old iTunes / print services) sometimes crash; the service then stays stopped until it is
restarted by an administrator, and UxPlay fails with dnssd error -65563.
"""
import subprocess

from winsharecast.infrastructure.paths import NO_WINDOW

SERVICE = "Bonjour Service"


def _run(args: list[str], timeout: float = 10) -> str:
    try:
        r = subprocess.run(args, capture_output=True, timeout=timeout, creationflags=NO_WINDOW)
        return (r.stdout + r.stderr).decode("utf-8", "ignore")
    except Exception:
        return ""


def state() -> str:
    """"running", "stopped" or "missing"."""
    out = _run(["sc", "query", SERVICE])
    if "1060" in out or ("STATE" not in out and "状态" not in out):
        return "missing"
    return "running" if "RUNNING" in out else "stopped"


def try_start() -> bool:
    _run(["sc", "start", SERVICE])
    return state() == "running"


def start_elevated() -> None:
    """Ask for admin once (UAC): start the service and make Windows restart it if it crashes again."""
    script = (f"Start-Service '{SERVICE}'; "
              f"sc.exe failure '{SERVICE}' reset= 86400 actions= restart/2000/restart/5000/restart/10000; "
              f"sc.exe config '{SERVICE}' start= auto")
    subprocess.Popen(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command",
                      f"Start-Process powershell -Verb RunAs -WindowStyle Hidden -Wait "
                      f"-ArgumentList '-NoProfile','-Command',\"{script}\""], creationflags=NO_WINDOW)
