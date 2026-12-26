"""iPhone / iPad / Mac screen mirroring receiver (AirPlay) powered by UxPlay (GPL-3.0)."""
import os
from pathlib import Path

from winsharecast.domain import Receiver, ReceiverKind
from winsharecast.domain.errors import BonjourMissing, ToolNotFound
from winsharecast.infrastructure.paths import find_uxplay

from .process import ManagedProcess


def bonjour_available(uxplay_dir: Path | None = None) -> bool:
    sysroot = Path(os.environ.get("SystemRoot", r"C:\Windows"))
    candidates = [sysroot / "System32" / "dnssd.dll", sysroot / "SysWOW64" / "dnssd.dll"]
    if uxplay_dir:
        candidates.append(uxplay_dir / "dnssd.dll")
    return any(c.is_file() for c in candidates)


class UxPlayReceiver(Receiver):
    kind = ReceiverKind.AIRPLAY

    def __init__(self):
        self._p = ManagedProcess()

    @property
    def running(self) -> bool:
        return self._p.running

    def start(self, name: str) -> None:
        exe = find_uxplay()
        if not exe:
            raise ToolNotFound("UxPlay")
        if not bonjour_available(exe.parent):
            raise BonjourMissing()
        # -nh: do not append @hostname; -reg: remember paired clients
        self._p.launch([str(exe), "-n", name, "-nh", "-reg"], cwd=str(exe.parent))

    def stop(self) -> None:
        self._p.kill()
