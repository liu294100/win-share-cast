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


def build_args(exe, name: str) -> list[str]:
    return [str(exe), "-n", name,
            "-nh",            # do not append "@hostname" to the name
            "-reg",           # remember paired clients
            "-hls",           # in-app videos (iPhone switches from mirroring to an HLS video URL)
            "-reset", "0",    # never drop the client on silence (paused / buffering videos)
            "-nohold",        # a new phone replaces the current one instead of being refused
            "-fps", "60"]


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
        self._p.launch(build_args(exe, name), cwd=str(exe.parent))

    def stop(self) -> None:
        self._p.kill()
