"""Helper for receivers that wrap an external program."""
import subprocess
import time

from winsharecast.domain.errors import ReceiverFailed
from winsharecast.infrastructure.paths import NO_WINDOW


class ManagedProcess:
    def __init__(self):
        self.proc: subprocess.Popen | None = None

    @property
    def running(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def launch(self, cmd: list[str], cwd: str | None = None, settle: float = 1.5) -> None:
        self.proc = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                     creationflags=NO_WINDOW)
        end = time.time() + settle
        while time.time() < end:
            if self.proc.poll() is not None:
                out = (self.proc.stdout.read() or b"").decode(errors="ignore").strip().splitlines()
                self.proc = None
                raise ReceiverFailed(" | ".join(out[-3:]))
            time.sleep(0.1)

    def kill(self) -> None:
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(3)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        self.proc = None
