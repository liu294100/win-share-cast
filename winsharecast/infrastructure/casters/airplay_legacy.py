
"""Classic AirPlay video protocol (HTTP /play, /scrub, /rate, /stop).

Used by TV boxes that advertise AirPlay but are not real Apple TVs (电视果, Xiaomi/Huawei boxes,
LeTV, many Android TVs with "AirPlay" apps) and by Apple TV 2/3. All requests must travel on
ONE persistent TCP connection: these receivers tie the playback session to the socket and
hang or stop playing when a new connection is opened.
"""
import plistlib
import socket
import threading
import uuid

from winsharecast.domain import PlaybackStatus
from winsharecast.domain.errors import DeviceUnavailable

UA = "AirPlay/320.20"


def parse_parameters(body: bytes) -> dict[str, float]:
    out = {}
    for line in body.decode("utf-8", "ignore").splitlines():
        key, _, value = line.partition(":")
        try:
            out[key.strip()] = float(value)
        except ValueError:
            pass
    return out


class LegacyAirPlaySession:
    def __init__(self, host: str, port: int, timeout: float = 10):
        self.host, self.port, self.timeout = host, port, timeout
        self.session_id = str(uuid.uuid4()).upper()
        self._sock: socket.socket | None = None
        self._lock = threading.Lock()
        self._buf = b""

    # ------------------------------------------------------------ transport
    def _connect(self) -> socket.socket:
        if self._sock is None:
            try:
                self._sock = socket.create_connection((self.host, self.port), timeout=self.timeout)
            except OSError as e:
                raise DeviceUnavailable(str(e)) from e
            self._buf = b""
        return self._sock

    def _read_response(self, sock) -> tuple[int, bytes]:
        while b"\r\n\r\n" not in self._buf:
            chunk = sock.recv(65536)
            if not chunk:
                raise ConnectionError("closed")
            self._buf += chunk
        head, _, rest = self._buf.partition(b"\r\n\r\n")
        lines = head.split(b"\r\n")
        status = int(lines[0].split()[1])
        length = 0
        for line in lines[1:]:
            k, _, v = line.partition(b":")
            if k.strip().lower() == b"content-length":
                length = int(v.strip() or 0)
        while len(rest) < length:
            chunk = sock.recv(65536)
            if not chunk:
                raise ConnectionError("closed")
            rest += chunk
        body, self._buf = rest[:length], rest[length:]
        return status, body

    def request(self, method: str, path: str, body: bytes = b"", ctype: str | None = None) -> tuple[int, bytes]:
        head = (f"{method} {path} HTTP/1.1\r\nHost: {self.host}:{self.port}\r\nUser-Agent: {UA}\r\n"
                f"X-Apple-Session-ID: {self.session_id}\r\nContent-Length: {len(body)}\r\n")
        if ctype:
            head += f"Content-Type: {ctype}\r\n"
        data = head.encode() + b"\r\n" + body
        with self._lock:
            for attempt in (1, 2):              # reconnect once if the box dropped the socket
                try:
                    sock = self._connect()
                    sock.sendall(data)
                    return self._read_response(sock)
                except (OSError, ConnectionError, ValueError, IndexError) as e:
                    self._close_socket()
                    if attempt == 2:
                        raise DeviceUnavailable(f"{method} {path}: {e}") from e
        raise DeviceUnavailable(path)

    def _close_socket(self):
        if self._sock:
            try:
                self._sock.close()
            except OSError:
                pass
        self._sock = None

    # ------------------------------------------------------------ commands
    def server_info(self) -> dict:
        status, body = self.request("GET", "/server-info")
        if status != 200:
            raise DeviceUnavailable(f"server-info HTTP {status}")
        try:
            return plistlib.loads(body)
        except Exception:
            return {}

    def play(self, url: str, start: float = 0.0) -> None:
        body = plistlib.dumps({"Content-Location": url, "Start-Position": float(start)}, fmt=plistlib.FMT_BINARY)
        status, _ = self.request("POST", "/play", body, "application/x-apple-binary-plist")
        if status in (400, 415):    # very old receivers only accept text/parameters
            text = f"Content-Location: {url}\nStart-Position: {start}\n".encode()
            status, _ = self.request("POST", "/play", text, "text/parameters")
        if status != 200:
            raise DeviceUnavailable(f"play HTTP {status}")

    def scrub(self) -> tuple[float, float]:
        status, body = self.request("GET", "/scrub")
        p = parse_parameters(body) if status == 200 else {}
        return p.get("position", 0.0), p.get("duration", 0.0)

    def playback_info(self) -> dict:
        status, body = self.request("GET", "/playback-info")
        if status != 200 or not body:
            return {}
        try:
            return plistlib.loads(body)
        except Exception:
            return {}

    def rate(self, value: float) -> None:
        self.request("POST", f"/rate?value={value:.6f}")

    def seek(self, seconds: float) -> None:
        self.request("POST", f"/scrub?position={seconds:.6f}")

    def volume(self, fraction: float) -> None:
        self.request("POST", f"/volume?volume={max(0.0, min(1.0, fraction)):.6f}")

    def stop(self) -> None:
        try:
            self.request("POST", "/stop")
        except Exception:
            pass
        finally:
            with self._lock:
                self._close_socket()

    def status(self) -> PlaybackStatus:
        info = self.playback_info()
        if info:
            pos, dur = float(info.get("position", 0) or 0), float(info.get("duration", 0) or 0)
            rate = float(info.get("rate", 0) or 0)
            # many boxes report rate 0 while the position keeps moving; trust the clock instead
            return PlaybackStatus(pos, dur, rate > 0 or bool(info.get("readyToPlay")), "PLAYING" if rate > 0 else "")
        pos, dur = self.scrub()
        return PlaybackStatus(pos, dur, dur > 0, "")
