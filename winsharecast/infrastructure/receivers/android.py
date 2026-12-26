"""Android screen mirroring through scrcpy / adb (USB or Wi-Fi)."""
import subprocess
import time

from winsharecast.domain import Receiver, ReceiverKind
from winsharecast.domain.errors import NoAndroidDevice, ToolNotFound
from winsharecast.infrastructure.paths import NO_WINDOW, find_adb, find_scrcpy

from .process import ManagedProcess


def _adb(*args: str, timeout: float = 15) -> str:
    adb = find_adb()
    if not adb:
        raise ToolNotFound("adb")
    res = subprocess.run([adb, *args], capture_output=True, timeout=timeout, creationflags=NO_WINDOW)
    return (res.stdout + res.stderr).decode(errors="ignore")


def parse_devices(output: str) -> list[tuple[str, str]]:
    """Returns [(serial, description)] for devices in the `device` state."""
    devices = []
    for line in output.splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "device":
            model = next((p.split(":", 1)[1] for p in parts[2:] if p.startswith("model:")), "")
            devices.append((parts[0], model.replace("_", " ")))
    return devices


def adb_devices() -> list[tuple[str, str]]:
    return parse_devices(_adb("devices", "-l"))


def adb_connect(address: str) -> str:
    if ":" not in address:
        address += ":5555"
    return _adb("connect", address).strip()


def adb_pair(address: str, code: str) -> str:
    return _adb("pair", address, code).strip()


def parse_mdns(output: str) -> dict[str, list[str]]:
    """`adb mdns services` -> {"pair": ["ip:port"...], "connect": [...]} (Android 11+ Wireless debugging)."""
    found: dict[str, list[str]] = {"pair": [], "connect": []}
    for line in output.splitlines():
        parts = line.split()
        if len(parts) < 3 or ":" not in parts[-1]:
            continue
        kind = "pair" if "_adb-tls-pairing" in line else ("connect" if "_adb-tls-connect" in line else None)
        if kind and parts[-1] not in found[kind]:
            found[kind].append(parts[-1])
    return found


def adb_mdns() -> dict[str, list[str]]:
    return parse_mdns(_adb("mdns", "services", timeout=8))


def adb_wifi_from_usb(serial: str) -> str:
    """Switch a USB-connected phone to Wi-Fi adb (works on every Android version) and connect to it."""
    out = _adb("-s", serial, "shell", "ip", "-f", "inet", "addr", "show", "wlan0")
    ip = next((l.split()[1].split("/")[0] for l in out.splitlines() if l.strip().startswith("inet ")), None)
    if not ip:
        raise NoAndroidDevice()
    _adb("-s", serial, "tcpip", "5555")
    time.sleep(1.5)
    return adb_connect(f"{ip}:5555")


def auto_connect() -> list[str]:
    """Connect to every phone advertising Wireless debugging on the LAN (already paired ones)."""
    done = []
    for address in adb_mdns().get("connect", []):
        msg = adb_connect(address)
        if "connected" in msg:
            done.append(address)
    return done


class AndroidReceiver(Receiver):
    kind = ReceiverKind.ANDROID

    def __init__(self):
        self._p = ManagedProcess("scrcpy")
        self.serial: str | None = None
        self.screen_off = False

    @property
    def running(self) -> bool:
        return self._p.running

    def start(self, name: str) -> None:
        exe = find_scrcpy()
        if not exe:
            raise ToolNotFound("scrcpy")
        devices = adb_devices()
        if not devices:
            try:
                auto_connect()
            except Exception:
                pass
            devices = adb_devices()
        if not devices:
            raise NoAndroidDevice()
        serial = self.serial if self.serial in dict(devices) else devices[0][0]
        wifi = ":" in serial
        args = [exe, "-s", serial, "--window-title", f"{name} - Android", "--stay-awake", "--max-fps", "60",
                "--audio-codec=aac", "--turn-screen-off" if self.screen_off else "--no-power-on"]
        if wifi:
            args += ["--video-bit-rate=8M", "--max-size=1920"]     # keep Wi-Fi smooth
        self._p.launch([a for a in args if a != "--no-power-on"], settle=2.5)

    def stop(self) -> None:
        self._p.kill()
