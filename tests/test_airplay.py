
import plistlib
import socket
import threading
import unittest

from winsharecast.infrastructure.casters.airplay_legacy import LegacyAirPlaySession, parse_parameters
from winsharecast.infrastructure.receivers.uxplay import build_args


class FakeBox(threading.Thread):
    """Classic AirPlay receiver that, like 电视果, only works on one persistent connection."""

    def __init__(self):
        super().__init__(daemon=True)
        self.srv = socket.socket()
        self.srv.bind(("127.0.0.1", 0))
        self.srv.listen(5)
        self.port = self.srv.getsockname()[1]
        self.connections, self.requests = 0, []
        self.position, self.rate = 0.0, 1.0

    def run(self):
        while True:
            try:
                conn, _ = self.srv.accept()
            except OSError:
                return
            self.connections += 1
            threading.Thread(target=self.serve, args=(conn,), daemon=True).start()

    def serve(self, conn):
        buf = b""
        while True:
            while b"\r\n\r\n" not in buf:
                chunk = conn.recv(4096)
                if not chunk:
                    return
                buf += chunk
            head, _, rest = buf.partition(b"\r\n\r\n")
            lines = head.decode().split("\r\n")
            n = next((int(l.split(":")[1]) for l in lines if l.lower().startswith("content-length")), 0)
            while len(rest) < n:
                rest += conn.recv(4096)
            body, buf = rest[:n], rest[n:]
            method, path = lines[0].split()[:2]
            self.requests.append((method, path, body))
            out = b""
            if path == "/scrub" and method == "GET":
                out = f"duration: 60\nposition: {self.position}\n".encode()
            elif path.startswith("/scrub?position="):
                self.position = float(path.split("=")[1])
            elif path.startswith("/rate?value="):
                self.rate = float(path.split("=")[1])
            elif path == "/playback-info":
                out = plistlib.dumps({"duration": 60.0, "position": self.position, "rate": self.rate})
            conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: " + str(len(out)).encode() + b"\r\n\r\n" + out)


class LegacyTest(unittest.TestCase):
    def test_parameters(self):
        self.assertEqual(parse_parameters(b"duration: 60\nposition: 12.5\n"), {"duration": 60.0, "position": 12.5})

    def test_single_connection_session(self):
        box = FakeBox()
        box.start()
        s = LegacyAirPlaySession("127.0.0.1", box.port, timeout=3)
        s.play("http://x/a.mp4")
        s.rate(0)
        s.seek(40)
        s.rate(1)
        st = s.status()
        self.assertEqual((st.position, st.duration, st.playing), (40.0, 60.0, True))
        s.stop()
        self.assertEqual(box.connections, 1)                    # everything on ONE connection
        play_body = plistlib.loads(box.requests[0][2])
        self.assertEqual(play_body["Content-Location"], "http://x/a.mp4")
        box.srv.close()


class UxPlayArgsTest(unittest.TestCase):
    def test_args(self):
        args = build_args("uxplay.exe", "PC")
        self.assertIn("-nohold", args)
        self.assertNotIn("-hls", args)
        self.assertIn("-hls", build_args("uxplay.exe", "PC", hls=True))
        self.assertEqual(args[args.index("-reset") + 1], "0")


if __name__ == "__main__":
    unittest.main()
