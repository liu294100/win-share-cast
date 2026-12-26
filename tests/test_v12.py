
import threading
import time
import unittest
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from winsharecast.application.media_planner import restart_label
from winsharecast.domain import CastOptions, MediaPlan, Protocol
from winsharecast.infrastructure.casters.dlna import build_didl
from winsharecast.infrastructure.display import list_monitors
from winsharecast.infrastructure.media.server import parse_time_seek
from winsharecast.infrastructure.receivers import upnp_xml as ux
from winsharecast.infrastructure.receivers.dlna_renderer import DlnaRenderer, soap_args
from winsharecast.infrastructure.receivers.site_headers import headers_for
from winsharecast.infrastructure.streaming.ffmpeg import capture_args


class DisplayTest(unittest.TestCase):
    def test_region_args(self):
        args = capture_args(CastOptions(region=(1920, 0, 1601, 900)))
        i = args.index("-offset_x")
        self.assertEqual(args[i:i + 6], ["-offset_x", "1920", "-offset_y", "0", "-video_size", "1600x900"])
        self.assertNotIn("-offset_x", capture_args(CastOptions(region=None)))
        self.assertNotIn("-thread_queue_size", capture_args(CastOptions(), ["-f", "s16le", "-i", "pipe:0"]))

    def test_list_monitors(self):
        mons = list_monitors()
        if mons:
            self.assertTrue(mons[0].primary)
            self.assertEqual([m.index for m in mons], list(range(len(mons))))


class SeekTest(unittest.TestCase):
    def test_time_seek_header(self):
        self.assertEqual(parse_time_seek("npt=120.5-"), 120.5)
        self.assertEqual(parse_time_seek("npt=0:02:03.5-0:10:00"), 123.5)
        self.assertIsNone(parse_time_seek(None))
        self.assertIsNone(parse_time_seek("bytes=0-"))

    def test_restart_label(self):
        self.assertEqual(restart_label(Protocol.DLNA, "direct"), "ts")
        self.assertEqual(restart_label(Protocol.AIRPLAY, "direct"), "hls")
        self.assertEqual(restart_label(Protocol.CHROMECAST, "direct"), "fmp4")
        self.assertEqual(restart_label(Protocol.DLNA, "ps"), "ps")

    def test_plan_modes(self):
        self.assertTrue(MediaPlan("u", "video/mp4", seek_mode="byte").native_seek)
        self.assertFalse(MediaPlan("u", "video/mp2t", seek_mode="time").native_seek)

    def test_didl_duration_and_flags(self):
        xml = build_didl("http://a/b", "video/mp2t", "x", True, 3725, None, "time")
        self.assertIn('duration="1:02:05.000"', xml)
        self.assertIn("DLNA.ORG_OP=10", xml)
        xml = build_didl("http://a/b", "video/mp4", "x", True, 60, 1234, "byte")
        self.assertIn("DLNA.ORG_OP=01", xml)
        self.assertIn('size="1234"', xml)


class HeadersTest(unittest.TestCase):
    def test_referers(self):
        ua, extra = headers_for("https://upos-sz-mirrorcos.bilivideo.com/x.m4s")
        self.assertIn("Referer: https://www.bilibili.com/", extra)
        self.assertTrue(ua.startswith("Bilibili"))
        self.assertEqual(headers_for("https://apd-vlive.apdcdn.tc.qq.com/a.mp4")[1], ["Referer: https://v.qq.com/"])
        self.assertEqual(headers_for("http://192.168.1.2/a.mp4")[1], [])

    def test_soap_args_unescape(self):
        body = b"<CurrentURI>http://a/b?x=1&amp;y=2</CurrentURI>"
        self.assertEqual(soap_args(body)["CurrentURI"], "http://a/b?x=1&y=2")


class FakePlayer:
    alive = True

    def __init__(self):
        self.props = {"idle-active": False, "pause": False, "time-pos": 5, "duration": 60, "path": "x"}
        self.loads = []

    def load(self, url, ua=None, headers=None, start=0.0): self.loads.append((url, ua, headers))
    def get(self, prop, default=None): return self.props.get(prop, default)
    def command(self, *c): return None
    def stop_playback(self): self.props["idle-active"] = True
    def ensure_started(self): pass
    def quit(self): pass


class EventingTest(unittest.TestCase):
    def test_subscribe_and_notify(self):
        received = []

        class Cb(BaseHTTPRequestHandler):
            def do_NOTIFY(self):
                n = int(self.headers["Content-Length"])
                received.append((self.headers["SID"], self.rfile.read(n)))
                self.send_response(200)
                self.end_headers()

            def log_message(self, *a): pass

        cb = ThreadingHTTPServer(("127.0.0.1", 0), Cb)
        threading.Thread(target=cb.serve_forever, daemon=True).start()
        r = DlnaRenderer()
        r.player = FakePlayer()
        try:
            sub = r.subscribe("AVTransport", f"<http://127.0.0.1:{cb.server_address[1]}/evt>", "Second-300", None)
            self.assertTrue(sub.sid.startswith("uuid:"))
            r.handle("AVTransport", "SetAVTransportURI", {"CurrentURI": "https://x.bilivideo.com/a.mp4"})
            self.assertEqual(r.player.loads[0][2], ["Referer: https://www.bilibili.com/"])
            deadline = time.time() + 3
            while len(received) < 2 and time.time() < deadline:
                time.sleep(0.05)
            self.assertGreaterEqual(len(received), 2)            # initial + after SetAVTransportURI
            body = b"".join(b for _, b in received)
            self.assertIn(b"TransportState", body)
            self.assertIn(b"PLAYING", body)
            renewed = r.subscribe("AVTransport", "", "Second-600", sub.sid)
            self.assertIs(renewed, sub)
            r.unsubscribe(sub.sid)
            self.assertNotIn(sub.sid, r._subs)
        finally:
            cb.shutdown()
            cb.server_close()

    def test_last_change_xml(self):
        import xml.etree.ElementTree as ET
        inner = ux.last_change(ux.AVT_EVENT_NS, {"TransportState": "PLAYING", "AVTransportURI": "http://a?b=1&c=\"2\""})
        ET.fromstring(inner)
        ET.fromstring(ux.propertyset(inner))
        self.assertIn("LastChange", ux.SCPD["AVTransport"])

    def test_stable_uuid(self):
        self.assertEqual(DlnaRenderer().uuid, DlnaRenderer().uuid)


if __name__ == "__main__":
    unittest.main()
