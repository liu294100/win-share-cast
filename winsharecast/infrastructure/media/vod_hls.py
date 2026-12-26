"""Seekable HLS for files that must be transcoded.

The full VOD playlist (every segment, #EXT-X-ENDLIST) is published up front, so TVs and boxes
show a normal seek bar and their own remote can jump anywhere. Segments are produced on demand:
when a segment far from the encoder's position is requested, ffmpeg is restarted there. Keyframes
are forced on segment boundaries, so segments from different runs fit together.
"""
import math
import os
import shutil
import subprocess
import tempfile
import threading
import time

from winsharecast.infrastructure.paths import NO_WINDOW, find_ffmpeg
from winsharecast.infrastructure.proxy import child_env

from .profiles import input_args


class VodHls:
    def __init__(self, source, duration: float, build_args, seg: float = 6.0):
        self.source, self.duration, self.build_args, self.seg = source, float(duration), build_args, seg
        self.dir = tempfile.mkdtemp(prefix="winsharecast_vod_")
        self.count = max(1, math.ceil(self.duration / seg))
        self.proc: subprocess.Popen | None = None
        self.first = 0
        self._lock = threading.Lock()

    def playlist(self) -> bytes:
        lines = ["#EXTM3U", "#EXT-X-VERSION:3", f"#EXT-X-TARGETDURATION:{math.ceil(self.seg)}",
                 "#EXT-X-MEDIA-SEQUENCE:0", "#EXT-X-PLAYLIST-TYPE:VOD"]
        for i in range(self.count):
            d = min(self.seg, self.duration - i * self.seg)
            lines += [f"#EXTINF:{max(d, 0.1):.3f},", f"seg{i:05d}.ts"]
        lines.append("#EXT-X-ENDLIST")
        return ("\n".join(lines) + "\n").encode()

    def path(self, n: int) -> str:
        return os.path.join(self.dir, f"seg{n:05d}.ts")

    def _frontier(self) -> int:
        n = self.first
        while n < self.count and os.path.exists(self.path(n)):
            n += 1
        return n

    def _start(self, n: int) -> None:
        self._kill()
        start = n * self.seg
        cmd = [find_ffmpeg(), "-hide_banner", "-loglevel", "error", *input_args(self.source, start),
               "-i", self.source.uri, *self.build_args(self.dir, n, start)]
        self.proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL, creationflags=NO_WINDOW, env=child_env())
        self.first = n

    def segment(self, n: int, timeout: float = 45) -> str | None:
        if not 0 <= n < self.count:
            return None
        p = self.path(n)
        restarts = 0
        end = time.time() + timeout
        while time.time() < end:
            if os.path.exists(p):
                return p
            with self._lock:
                running = self.proc is not None and self.proc.poll() is None
                if not running or n < self.first or n > self._frontier() + 2:
                    if restarts >= 2:
                        return None
                    self._start(n)
                    restarts += 1
            time.sleep(0.1)
        return None

    def _kill(self) -> None:
        if self.proc and self.proc.poll() is None:
            self.proc.kill()
            try:
                self.proc.wait(3)
            except subprocess.TimeoutExpired:
                pass
        self.proc = None

    def close(self) -> None:
        with self._lock:
            self._kill()
        shutil.rmtree(self.dir, ignore_errors=True)
