"""Android screen mirroring through scrcpy / adb (USB or Wi-Fi)."""
import subprocess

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


class AndroidReceiver(Receiver):
    kind = ReceiverKind.ANDROID

    def __init__(self):
        self._p = ManagedProcess()
        self.serial: str | None = None

    @property
    def running(self) -> bool:
        return self._p.running

    def start(self, name: str) -> None:
        exe = find_scrcpy()
        if not exe:
            raise ToolNotFound("scrcpy")
        devices = adb_devices()
        if not devices:
            raise NoAndroidDevice()
        serial = self.serial if self.serial in dict(devices) else devices[0][0]
        self._p.launch([exe, "-s", serial, "--window-title", f"{name} - Android",
                        "--stay-awake", "--max-fps", "60"], settle=2.5)

    def stop(self) -> None:
        self._p.kill()
