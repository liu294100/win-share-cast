"""One shared HTTP server that exposes files, transcoded streams and HLS folders."""
import os
import shutil
import subprocess
import tempfile
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import quote

from winsharecast.domain import MediaSource
from winsharecast.domain.errors import MediaPlaybackFailed, ToolNotFound
from winsharecast.infrastructure.network import ip_for, local_ip
from winsharecast.infrastructure.paths import NO_WINDOW, find_ffmpeg

from winsharecast.infrastructure.proxy import child_env

from .profiles import input_args
from .vod_hls import VodHls

DLNA_FLAGS = "01700000000000000000000000000000"
_NET_ERRORS = (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError)


class _Route:
    def __init__(self, kind, mime="", path="", source=None, out_args=None, directory="", start=0.0, duration=None,
                 job=None):
        self.kind, self.mime, self.path, self.job = kind, mime, path, job
        self.source, self.out_args, self.directory = source, out_args or [], directory
        self.start, self.duration = start, duration


def parse_time_seek(header: str | None) -> float | None:
    """`TimeSeekRange.dlna.org: npt=123.5-` or `npt=0:02:03.5-` -> seconds."""
    if not header or "npt=" not in header:
        return None
    first = header.split("npt=", 1)[1].split("-", 1)[0].strip()
    try:
        total = 0.0
        for part in first.split(":"):
            total = total * 60 + float(part)
        return total
    except ValueError:
        return None


def parse_range(header: str | None, size: int) -> tuple[int, int, bool]:
    """Returns (start, end, is_partial) for an HTTP Range header."""
    if not header or not header.startswith("bytes="):
        return 0, size - 1, False
    spec = header[6:].split(",")[0].strip()
    first, _, last = spec.partition("-")
    try:
        if first == "":
            n = int(last)
            return max(0, size - n), size - 1, True
        start = int(first)
        end = int(last) if last else size - 1
    except ValueError:
        return 0, size - 1, False
    start = min(start, size - 1)
    return start, min(end, size - 1), True


class _QuietServer(ThreadingHTTPServer):
    def handle_error(self, request, client_address):
        pass            # TVs drop connections all the time (seek, probe, stop)


class MediaServer:
    def __init__(self, peer: str | None = None):
        self.ip = ip_for(peer) if peer else local_ip()
        self.port = 0
        self._routes: dict[str, _Route] = {}
        self._lock = threading.Lock()
        self._httpd = None
        self._procs: list[subprocess.Popen] = []
        self._tmpdirs: list[str] = []
        self._jobs: list[VodHls] = []

    # ------------------------------------------------------------ routes
    def _url(self, kind: str, token: str, name: str) -> str:
        return f"http://{self.ip}:{self.port}/{kind}/{token}/{quote(name)}"

    def add_file(self, path: str, mime: str) -> str:
        self._ensure()
        token = uuid.uuid4().hex[:12]
        self._routes[token] = _Route("f", mime=mime, path=path)
        return self._url("f", token, "media" + os.path.splitext(path)[1].lower())

    def add_transcode(self, source: MediaSource, out_args: list[str], mime: str, ext: str,
                      start: float = 0.0, duration: float | None = None) -> str:
        if not find_ffmpeg():
            raise ToolNotFound("ffmpeg")
        self._ensure()
        token = uuid.uuid4().hex[:12]
        self._routes[token] = _Route("t", mime=mime, source=source, out_args=out_args, start=start,
                                     duration=duration)
        return self._url("t", token, "stream." + ext)

    def add_hls(self, source: MediaSource, build_args, timeout: float = 25, start: float = 0.0) -> str:
        ffmpeg = find_ffmpeg()
        if not ffmpeg:
            raise ToolNotFound("ffmpeg")
        self._ensure()
        outdir = tempfile.mkdtemp(prefix="winsharecast_hls_")
        self._tmpdirs.append(outdir)
        cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", *input_args(source, start), "-i", source.uri,
               *build_args(outdir)]
        proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NO_WINDOW,
                                env=child_env())
        self._procs.append(proc)
        playlist = os.path.join(outdir, "index.m3u8")
        end = time.time() + timeout
        while time.time() < end:
            if proc.poll() is not None and not os.path.exists(playlist):
                raise MediaPlaybackFailed("ffmpeg exited")
            if os.path.exists(playlist) and ".ts" in open(playlist, encoding="utf-8", errors="ignore").read():
                break
            time.sleep(0.3)
        token = uuid.uuid4().hex[:12]
        self._routes[token] = _Route("d", directory=outdir)
        return self._url("d", token, "index.m3u8")

    def add_vod_hls(self, source: MediaSource, duration: float, build_args, seg: float = 6.0) -> str:
        if not find_ffmpeg():
            raise ToolNotFound("ffmpeg")
        self._ensure()
        job = VodHls(source, duration, build_args, seg)
        self._jobs.append(job)
        token = uuid.uuid4().hex[:12]
        self._routes[token] = _Route("v", job=job)
        threading.Thread(target=job.segment, args=(0,), daemon=True).start()     # warm up the first segment
        return self._url("v", token, "index.m3u8")

    def clear(self) -> None:
        for job in self._jobs:
            job.close()
        self._jobs.clear()
        for p in self._procs:
            if p.poll() is None:
                p.kill()
        self._procs.clear()
        for d in self._tmpdirs:
            shutil.rmtree(d, ignore_errors=True)
        self._tmpdirs.clear()
        self._routes.clear()

    def stop(self) -> None:
        self.clear()
        if self._httpd:
            self._httpd.shutdown()
            self._httpd.server_close()
            self._httpd = None

    # ------------------------------------------------------------ http
    def _ensure(self) -> None:
        with self._lock:
            if self._httpd:
                return
            self._httpd = _QuietServer(("0.0.0.0", 0), self._make_handler())
            self._httpd.daemon_threads = True
            self.port = self._httpd.server_address[1]
            threading.Thread(target=self._httpd.serve_forever, daemon=True).start()

    def _make_handler(self):
        media = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *args):
                pass

            def _route(self):
                parts = self.path.split("?")[0].split("/")
                if len(parts) < 3:
                    return None, ""
                return media._routes.get(parts[2]), (parts[3] if len(parts) > 3 else "")

            def _head(self, status, mime, length=None, extra=None, time_seek=False):
                self.send_response(status)
                self.send_header("Content-Type", mime)
                if length is not None:
                    self.send_header("Content-Length", str(length))
                self.send_header("Accept-Ranges", "bytes" if length is not None else "none")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("transferMode.dlna.org", "Streaming")
                op = "01" if length is not None else ("10" if time_seek else "00")
                self.send_header("contentFeatures.dlna.org",
                                 f"DLNA.ORG_OP={op};DLNA.ORG_CI={'0' if length is not None else '1'};"
                                 f"DLNA.ORG_FLAGS={DLNA_FLAGS}")
                for k, v in (extra or {}).items():
                    self.send_header(k, v)
                self.send_header("Connection", "close")
                self.end_headers()

            def do_HEAD(self):
                self._serve(head_only=True)

            def do_GET(self):
                self._serve(head_only=False)

            def _serve(self, head_only):
                route, name = self._route()
                if route is None:
                    self.send_error(404)
                    return
                try:
                    if route.kind == "f":
                        self._file(route, head_only)
                    elif route.kind == "t":
                        self._transcode(route, head_only)
                    elif route.kind == "v":
                        self._vod(route, name, head_only)
                    else:
                        self._dir(route, name, head_only)
                except _NET_ERRORS:
                    pass

            def _file(self, route, head_only):
                size = os.path.getsize(route.path)
                start, end, partial = parse_range(self.headers.get("Range"), size)
                length = max(0, end - start + 1)
                extra = {"Content-Range": f"bytes {start}-{end}/{size}"} if partial else {}
                self._head(206 if partial else 200, route.mime, length, extra)
                if head_only:
                    return
                with open(route.path, "rb") as f:
                    f.seek(start)
                    left = length
                    while left > 0:
                        chunk = f.read(min(262144, left))
                        if not chunk:
                            break
                        self.wfile.write(chunk)
                        left -= len(chunk)

            def _transcode(self, route, head_only):
                start = route.start
                extra = {}
                seek = parse_time_seek(self.headers.get("TimeSeekRange.dlna.org"))
                if seek is not None and route.duration:          # the TV's own seek bar / remote
                    start = min(seek, max(0.0, route.duration - 1))
                    d = route.duration
                    extra["TimeSeekRange.dlna.org"] = f"npt={start:.3f}-{d:.3f}/{d:.3f}"
                self._head(200, route.mime, None, extra, time_seek=bool(route.duration))
                if head_only:
                    return
                cmd = [find_ffmpeg(), "-hide_banner", "-loglevel", "error", *input_args(route.source, start),
                       "-i", route.source.uri, *route.out_args, "pipe:1"]
                proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                        creationflags=NO_WINDOW, env=child_env())
                try:
                    while True:
                        chunk = proc.stdout.read1(65536)
                        if not chunk:
                            break
                        self.wfile.write(chunk)
                finally:
                    proc.kill()

            def _send_bytes(self, mime, data, head_only):
                self.send_response(200)
                self.send_header("Content-Type", mime)
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                if not head_only:
                    self.wfile.write(data)

            def _vod(self, route, name, head_only):
                job = route.job
                if name.endswith(".m3u8"):
                    self._send_bytes("application/vnd.apple.mpegurl", job.playlist(), head_only)
                    return
                try:
                    n = int(name.removeprefix("seg").removesuffix(".ts"))
                except ValueError:
                    self.send_error(404)
                    return
                path = job.segment(n)
                if not path:
                    self.send_error(503)
                    return
                with open(path, "rb") as f:
                    self._send_bytes("video/mp2t", f.read(), head_only)

            def _dir(self, route, name, head_only):
                fp = os.path.join(route.directory, os.path.basename(name))
                if not os.path.isfile(fp):
                    self.send_error(404)
                    return
                mime = ("application/vnd.apple.mpegurl" if fp.endswith(".m3u8") else
                        "video/mp2t" if fp.endswith(".ts") else "application/octet-stream")
                size = os.path.getsize(fp)
                self.send_response(200)
                self.send_header("Content-Type", mime)
                self.send_header("Content-Length", str(size))
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                if not head_only:
                    with open(fp, "rb") as f:
                        shutil.copyfileobj(f, self.wfile)

        return Handler
