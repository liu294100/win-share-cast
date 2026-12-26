import json
import os
import tempfile
import threading
import unittest
import urllib.request

from winsharecast.application.media_planner import candidate_labels, direct_ok, mime_for
from winsharecast.domain import MediaInfo, MediaKind, MediaSource, Protocol
from winsharecast.domain.timefmt import fmt_time, parse_time
from winsharecast.infrastructure.casters.dlna import build_didl, parse_sink, parse_soap
from winsharecast.infrastructure.media.probe import parse_probe
from winsharecast.infrastructure.media.server import MediaServer, parse_range

H264 = MediaInfo(duration=60, vcodec="h264", acodec="aac", pix_fmt="yuv420p")
HEVC = MediaInfo(duration=60, vcodec="hevc", acodec="aac", pix_fmt="yuv420p10le")


class SourceTest(unittest.TestCase):
    def test_kinds(self):
        self.assertIs(MediaSource(r"C:\v\a.mp4").kind, MediaKind.FILE)
        self.assertIs(MediaSource("https://x.com/a/b.m3u8?token=1").kind, MediaKind.HLS)
        self.assertIs(MediaSource("https://x.com/a.mp4").kind, MediaKind.URL)
        self.assertEqual(MediaSource("https://x.com/a/My%20Movie.mkv?x=1").title, "My Movie.mkv")
        self.assertEqual(MediaSource("https://x.com/a/b.MP4").extension, ".mp4")

    def test_time(self):
        self.assertEqual(fmt_time(3725), "1:02:05")
        self.assertEqual(parse_time("1:02:05"), 3725)
        self.assertEqual(parse_time("NOT_IMPLEMENTED"), 0.0)


class PlannerTest(unittest.TestCase):
    def test_mime(self):
        self.assertEqual(mime_for(".MKV"), "video/x-matroska")

    def test_direct_rules(self):
        src = MediaSource("a.mp4")
        self.assertTrue(direct_ok(Protocol.DLNA, src, H264))
        self.assertFalse(direct_ok(Protocol.DLNA, src, HEVC))
        self.assertFalse(direct_ok(Protocol.DLNA, MediaSource("a.mkv"), H264))
        self.assertTrue(direct_ok(Protocol.CHROMECAST, MediaSource("a.mkv"), H264))

    def test_dlna_order(self):
        labels = candidate_labels(Protocol.DLNA, MediaSource("a.mp4"), H264, {"video/mp4"})
        self.assertEqual(labels, ["direct", "ts", "ts-transcode", "ps"])
        labels = candidate_labels(Protocol.DLNA, MediaSource("a.mkv"), H264, None)
        self.assertEqual(labels[0], "ts")
        labels = candidate_labels(Protocol.DLNA, MediaSource("a.mp4"), H264, {"video/mpeg"})
        self.assertNotIn("direct", labels)

    def test_hls_sources(self):
        src = MediaSource("https://x.com/live.m3u8")
        self.assertEqual(candidate_labels(Protocol.CHROMECAST, src, MediaInfo(), None)[0], "direct-hls")
        self.assertEqual(candidate_labels(Protocol.AIRPLAY, src, MediaInfo(), None)[0], "direct-hls")
        tv = candidate_labels(Protocol.DLNA, src, MediaInfo(), {"video/mp4"})
        self.assertEqual(tv[0], "ts")                       # TV can't do HLS -> transcode to TS
        tv = candidate_labels(Protocol.DLNA, src, MediaInfo(), {"application/vnd.apple.mpegurl"})
        self.assertEqual(tv[0], "direct-hls")

    def test_airplay(self):
        self.assertEqual(candidate_labels(Protocol.AIRPLAY, MediaSource("a.mp4"), H264, None), ["direct", "hls"])
        self.assertEqual(candidate_labels(Protocol.AIRPLAY, MediaSource("a.mkv"), H264, None), ["hls"])


class DlnaTest(unittest.TestCase):
    def test_sink(self):
        sink = "http-get:*:video/mp4:*, http-get:*:video/mpeg:DLNA.ORG_PN=MPEG_PS_PAL,rtsp-rtp-udp:*:video/x:*"
        self.assertEqual(parse_sink(sink), {"video/mp4", "video/mpeg"})
        self.assertIsNone(parse_sink(""))

    def test_didl(self):
        xml = build_didl("http://1.2.3.4/a?x=1&y=2", "video/mp2t", "A & B")
        self.assertIn("A &amp; B", xml)
        self.assertIn("MPEG_TS_HD_NA", xml)
        self.assertIn("x=1&amp;y=2", xml)

    def test_soap(self):
        body = (b'<s:Envelope xmlns:s="x"><s:Body><u:R xmlns:u="y"><RelTime>0:01:02</RelTime>'
                b'<TrackDuration>0:10:00</TrackDuration></u:R></s:Body></s:Envelope>')
        self.assertEqual(parse_soap(body)["RelTime"], "0:01:02")


class ProbeTest(unittest.TestCase):
    def test_parse(self):
        data = {"format": {"format_name": "mov,mp4", "duration": "12.5"},
                "streams": [{"codec_type": "video", "codec_name": "h264", "pix_fmt": "yuv420p", "width": 1920, "height": 1080},
                            {"codec_type": "audio", "codec_name": "aac"}]}
        info = parse_probe(data)
        self.assertEqual((info.vcodec, info.acodec, info.duration, info.width), ("h264", "aac", 12.5, 1920))
        self.assertIsNone(parse_probe({"format": {"duration": "N/A"}}).duration)


class RangeTest(unittest.TestCase):
    def test_range(self):
        self.assertEqual(parse_range(None, 100), (0, 99, False))
        self.assertEqual(parse_range("bytes=10-19", 100), (10, 19, True))
        self.assertEqual(parse_range("bytes=90-", 100), (90, 99, True))
        self.assertEqual(parse_range("bytes=-10", 100), (90, 99, True))
        self.assertEqual(parse_range("bytes=50-500", 100), (50, 99, True))
        self.assertEqual(parse_range("garbage", 100), (0, 99, False))


class ServerTest(unittest.TestCase):
    def test_file_with_range(self):
        server = MediaServer()
        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as f:
            f.write(bytes(range(256)) * 4)
            path = f.name
        try:
            url = server.add_file(path, "video/mp4").replace(server.ip, "127.0.0.1")
            self.assertEqual(len(urllib.request.urlopen(url).read()), 1024)
            req = urllib.request.Request(url, headers={"Range": "bytes=10-19"})
            resp = urllib.request.urlopen(req)
            self.assertEqual(resp.status, 206)
            self.assertEqual(resp.read(), bytes(range(10, 20)))
            self.assertEqual(resp.headers["Content-Range"], "bytes 10-19/1024")
            head = urllib.request.urlopen(urllib.request.Request(url, method="HEAD"))
            self.assertEqual(head.headers["Content-Length"], "1024")
        finally:
            server.stop()
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
