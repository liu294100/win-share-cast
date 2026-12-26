"""iPhone / iPad / Mac screen mirroring receiver (AirPlay) powered by UxPlay (GPL-3.0)."""
import os
import threading
import time
from pathlib import Path

from winsharecast.domain import Receiver, ReceiverKind
from winsharecast.domain.errors import BonjourMissing, BonjourStopped, ToolNotFound
from winsharecast.infrastructure import bonjour
from winsharecast.infrastructure.paths import find_uxplay

from .process import ManagedProcess, tail


def bonjour_available(uxplay_dir: Path | None = None) -> bool:
    sysroot = Path(os.environ.get("SystemRoot", r"C:\Windows"))
    candidates = [sysroot / "System32" / "dnssd.dll", sysroot / "SysWOW64" / "dnssd.dll"]
    if uxplay_dir:
        candidates.append(uxplay_dir / "dnssd.dll")
    return any(c.is_file() for c in candidates)


def _dnssd_failed(log_file) -> bool:
    """True when the newest UxPlay run could not register with Bonjour."""
    try:
        text = log_file.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return False
    last = text.rsplit("UxPlay 1.", 1)[-1]
    return "dnssd_register" in last and "failed" in last


def build_args(exe, name: str, fullscreen: bool = False, hls: bool = False) -> list[str]:
    extra = ["-fs"] if fullscreen else []          # Alt+Enter toggles at any time
    if hls:
        extra.append("-hls")                       # YouTube app: PC downloads the video (needs internet/proxy)
    return [str(exe), "-n", name, *extra,
            "-nh",                      # do not append "@hostname" to the name
            "-reg",                     # remember paired clients
            "-reset", "0",              # never drop the client on silence (paused / buffering videos)
            "-nohold",                  # a new phone replaces the current one instead of being refused
            "-vs", "d3d11videosink",    # D3D11 output: stable when the phone rotates (d3d12 can crash)
            "-as", "wasapisink",
            "-fps", "60"]


class UxPlayReceiver(Receiver):
    kind = ReceiverKind.AIRPLAY

    def __init__(self):
        self._p = ManagedProcess("uxplay")
        self._wanted = False
        self._name = ""
        self.restarts = 0
        self.last_error = None

    @property
    def running(self) -> bool:
        return self._p.running

    def start(self, name: str) -> None:
        exe = find_uxplay()
        if not exe:
            raise ToolNotFound("UxPlay")
        if not bonjour_available(exe.parent) or bonjour.state() == "missing":
            raise BonjourMissing()
        if bonjour.state() != "running" and not bonjour.try_start():
            bonjour.start_elevated()             # UAC prompt; the user retries afterwards
            raise BonjourStopped()
        self._exe, self._name = exe, name
        self.last_error = None
        self._launch()
        time.sleep(1.5)
        if self._p.running and _dnssd_failed(self._p.log_file):
            self._p.kill()
            raise BonjourStopped()
        if not self._wanted:
            self._wanted = True
            threading.Thread(target=self._watchdog, daemon=True).start()

    def _launch(self):
        from winsharecast.infrastructure.proxy import child_env
        from winsharecast.infrastructure.settings import Settings
        st = Settings.load()
        self._p.launch(build_args(self._exe, self._name, st.receiver_fullscreen, st.airplay_hls),
                       cwd=str(self._exe.parent), env=child_env())

    def _watchdog(self):
        """UxPlay 1.73 aborts when a phone returns from a YouTube video to mirroring; bring it back.
        If Bonjour itself died, don't loop: report it instead (the GUI shows `last_error`)."""
        fails = 0
        while self._wanted:
            time.sleep(1.0)
            if not self._wanted or self._p.running:
                continue
            if bonjour.state() != "running" and not bonjour.try_start():
                self.last_error = BonjourStopped()
                self._wanted = False
                return
            try:
                self._launch()
                self.restarts += 1
                fails = 0
            except Exception as e:
                fails += 1
                if fails >= 3:
                    self.last_error = e
                    self._wanted = False
                    return
                time.sleep(3)

    def stop(self) -> None:
        self._wanted = False
        self._p.kill()
