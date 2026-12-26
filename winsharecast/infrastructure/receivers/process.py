"""Helper for receivers that wrap an external program.

Output goes to a log file, never to a pipe nobody reads: a full pipe blocks the child process,
which is exactly what froze UxPlay's video while audio kept playing.
"""
import subprocess
import time

from winsharecast.domain.errors import ReceiverFailed
from winsharecast.infrastructure.paths import NO_WINDOW, config_dir


def log_path(name: str):
    d = config_dir() / "logs"
    d.mkdir(parents=True, exist_ok=True)
    return d / f"{name}.log"


def tail(path, lines: int = 3) -> str:
    try:
        text = path.read_text(encoding="utf-8", errors="ignore").strip().splitlines()
    except OSError:
        return ""
    return " | ".join(text[-lines:])


class ManagedProcess:
    def __init__(self, name: str):
        self.name = name
        self.proc: subprocess.Popen | None = None
        self._log = None

    @property
    def log_file(self):
        return log_path(self.name)

    @property
    def running(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def launch(self, cmd: list[str], cwd: str | None = None, settle: float = 1.5, env=None) -> None:
        self._close_log()
        if self.log_file.exists() and self.log_file.stat().st_size > 2_000_000:
            self.log_file.replace(self.log_file.with_suffix(".old.log"))
        self._log = open(self.log_file, "ab")
        self.proc = subprocess.Popen(cmd, cwd=cwd, stdin=subprocess.DEVNULL, stdout=self._log,
                                     stderr=subprocess.STDOUT, creationflags=NO_WINDOW, env=env)
        end = time.time() + settle
        while time.time() < end:
            if self.proc.poll() is not None:
                self.proc = None
                self._close_log()
                raise ReceiverFailed(tail(self.log_file))
            time.sleep(0.1)

    def _close_log(self):
        if self._log:
            try:
                self._log.close()
            except OSError:
                pass
            self._log = None

    def kill(self) -> None:
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(3)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        self.proc = None
        self._close_log()
