"""Tiny HTTP servers that expose the live stream to receivers."""
import collections
import threading
import time
from http.server import BaseHTTPRequestHandler, SimpleHTTPRequestHandler

DLNA_FEATURES = "DLNA.ORG_PN=MPEG_TS_HD_NA;DLNA.ORG_OP=00;DLNA.ORG_FLAGS=01700000000000000000000000000000"


class HlsHandler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def guess_type(self, path):
        if str(path).endswith(".m3u8"):
            return "application/vnd.apple.mpegurl"
        if str(path).endswith(".ts"):
            return "video/mp2t"
        return super().guess_type(path)

    def log_message(self, *args):
        pass


class TsBroadcaster(threading.Thread):
    """Fans the ffmpeg MPEG-TS pipe out to every connected client."""

    def __init__(self, source, max_backlog: int = 500):
        super().__init__(daemon=True)
        self.source, self.max_backlog = source, max_backlog
        self._clients: list = []
        self._lock = threading.Lock()

    def run(self):
        while chunk := self.source.read(188 * 64):
            with self._lock:
                for q in self._clients:
                    q.append(chunk)
                    if len(q) > self.max_backlog:
                        q.clear()

    def subscribe(self):
        q = collections.deque()
        with self._lock:
            self._clients.append(q)
        return q

    def unsubscribe(self, q):
        with self._lock:
            self._clients = [c for c in self._clients if c is not q]


class TsHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def __init__(self, hub: TsBroadcaster, *args, **kwargs):
        self.hub = hub
        super().__init__(*args, **kwargs)

    def _headers(self):
        self.send_response(200)
        self.send_header("Content-Type", "video/mp2t")
        self.send_header("Connection", "close")
        self.send_header("transferMode.dlna.org", "Streaming")
        self.send_header("contentFeatures.dlna.org", DLNA_FEATURES)
        self.end_headers()

    def do_HEAD(self):
        self._headers()

    def do_GET(self):
        self._headers()
        q = self.hub.subscribe()
        try:
            while True:
                if q:
                    self.wfile.write(q.popleft())
                else:
                    time.sleep(0.005)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass
        finally:
            self.hub.unsubscribe(q)

    def log_message(self, *args):
        pass
