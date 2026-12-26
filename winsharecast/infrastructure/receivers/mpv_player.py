"""Minimal mpv controller over its JSON IPC named pipe."""
import itertools
import json
import os
import subprocess
import threading
import time

from winsharecast.domain.errors import ReceiverFailed, ToolNotFound
from winsharecast.infrastructure.paths import NO_WINDOW, find_mpv


class MpvPlayer:
    def __init__(self, title: str = "WinShareCast"):
        self.title = title
        self.pipe = rf"\\.\pipe\winsharecast-mpv-{os.getpid()}"
        self._proc: subprocess.Popen | None = None
        self._lock = threading.Lock()
        self._ids = itertools.count(1)

    @property
    def alive(self) -> bool:
        return self._proc is not None and self._proc.poll() is None

    def ensure_started(self) -> None:
        if self.alive:
            return
        exe = find_mpv()
        if not exe:
            raise ToolNotFound("mpv")
        self._proc = subprocess.Popen(
            [exe, "--idle=yes", "--force-window=no", "--keep-open=no", f"--title={self.title}",
             f"--input-ipc-server={self.pipe}", "--user-agent=Mozilla/5.0", "--hwdec=auto-safe",
             "--no-terminal", "--osc=yes"], creationflags=NO_WINDOW,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        end = time.time() + 5
        while time.time() < end:
            if self.command("get_property", "idle-active") is not None:
                return
            time.sleep(0.2)
        raise ReceiverFailed("mpv did not start")

    def command(self, *cmd):
        """Returns mpv's `data` field, or None when the command failed."""
        rid = next(self._ids)
        payload = json.dumps({"command": list(cmd), "request_id": rid}).encode() + b"\n"
        with self._lock:
            try:
                with open(self.pipe, "r+b", buffering=0) as f:
                    f.write(payload)
                    for _ in range(50):
                        line = f.readline()
                        if not line:
                            return None
                        msg = json.loads(line)
                        if msg.get("request_id") == rid:
                            return msg.get("data") if msg.get("error") == "success" else None
            except (OSError, ValueError):
                return None
        return None

    def get(self, prop: str, default=None):
        value = self.command("get_property", prop)
        return default if value is None else value

    def load(self, url: str) -> None:
        self.ensure_started()
        self.command("loadfile", url, "replace")
        self.command("set_property", "pause", False)

    def stop_playback(self) -> None:
        if self.alive:
            self.command("stop")

    def quit(self) -> None:
        if self.alive:
            self.command("quit")
            try:
                self._proc.wait(2)
            except subprocess.TimeoutExpired:
                self._proc.kill()
        self._proc = None
