"""Captures the desktop with ffmpeg and serves it over HTTP."""
import os
import shutil
import subprocess
import tempfile
import threading
import time
from functools import partial
from http.server import ThreadingHTTPServer

from winsharecast.domain.errors import FfmpegNotFound
from winsharecast.domain.models import CastOptions, StreamFormat
from winsharecast.infrastructure.network import free_port, ip_for, local_ip
from winsharecast.infrastructure.paths import find_ffmpeg

from . import ffmpeg
from .http_server import HlsHandler, TsBroadcaster, TsHandler

CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0


class ScreenStreamer:
    def __init__(self, fmt: StreamFormat, opts: CastOptions, peer: str | None = None):
        self.fmt, self.opts = fmt, opts
        self.ip, self.port = (ip_for(peer) if peer else local_ip()), free_port()
        self._proc = self._httpd = self._tmp = None
        self._audio = None
        self._had_audio = False

    @property
    def url(self) -> str:
        name = "live.m3u8" if self.fmt is StreamFormat.HLS else "live.ts"
        return f"http://{self.ip}:{self.port}/{name}"

    def start(self) -> str:
        exe = find_ffmpeg()
        if not exe:
            raise FfmpegNotFound()
        audio_in = None
        if self.opts.system_audio and not self.opts.audio_device:
            from winsharecast.infrastructure.audio import LoopbackAudio
            self._audio = LoopbackAudio.open_default()
            if self._audio:
                self._audio.gain = self.opts.volume / 100
            audio_in = self._audio.ffmpeg_input() if self._audio else None
        stdin = subprocess.PIPE if audio_in else subprocess.DEVNULL
        base = [exe, "-hide_banner", "-loglevel", "error"] + ffmpeg.capture_args(self.opts, audio_in)
        if self.fmt is StreamFormat.HLS:
            self._tmp = tempfile.mkdtemp(prefix="winsharecast_")
            playlist = os.path.join(self._tmp, "live.m3u8")
            self._proc = subprocess.Popen(base + ffmpeg.hls_output(playlist), stdin=stdin,
                                          creationflags=CREATE_NO_WINDOW)
            handler = partial(HlsHandler, directory=self._tmp)
        else:
            self._proc = subprocess.Popen(base + ffmpeg.mpegts_output(), stdin=stdin, stdout=subprocess.PIPE,
                                          bufsize=0, creationflags=CREATE_NO_WINDOW)
            hub = TsBroadcaster(self._proc.stdout)
            hub.start()
            handler = partial(TsHandler, hub)
        if self._audio:
            self._audio.start(self._proc.stdin)
            self._had_audio = True
        self._httpd = ThreadingHTTPServer(("0.0.0.0", self.port), handler)
        threading.Thread(target=self._httpd.serve_forever, daemon=True).start()
        if self.fmt is StreamFormat.HLS:
            self._wait_for(os.path.join(self._tmp, "live.m3u8"))
        return self.url

    @staticmethod
    def _wait_for(path: str, timeout: float = 15):
        end = time.time() + timeout
        while time.time() < end and not os.path.exists(path):
            time.sleep(0.3)

    def set_volume(self, percent: int) -> None:
        self.opts.volume = max(0, min(150, int(percent)))
        if self._audio:
            self._audio.gain = self.opts.volume / 100

    @property
    def has_audio(self) -> bool:
        return self._had_audio or bool(self.opts.audio_device)

    def stop(self) -> None:
        if self._audio:
            self._audio.stop()
            self._audio = None
        if self._proc and self._proc.poll() is None:
            self._proc.terminate()
        if self._httpd:
            self._httpd.shutdown()
        if self._tmp:
            shutil.rmtree(self._tmp, ignore_errors=True)
