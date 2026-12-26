import os
import unittest

from winsharecast.application.media_planner import candidate_labels
from winsharecast.domain import CastOptions, MediaInfo, MediaSource, Protocol
from winsharecast.infrastructure import proxy
from winsharecast.infrastructure.media.profiles import vod_hls_args
from winsharecast.infrastructure.media.vod_hls import VodHls
from winsharecast.infrastructure.receivers.uxplay import build_args
from winsharecast.infrastructure.settings import Settings
from winsharecast.infrastructure.streaming.ffmpeg import capture_args


class AudioArgsTest(unittest.TestCase):
    def test_loopback_input(self):
        pcm = ["-f", "s16le", "-ar", "48000", "-ac", "2", "-i", "pipe:0"]
        args = capture_args(CastOptions(), pcm)
        self.assertIn("pipe:0", args)
        self.assertEqual(args[args.index("-map"):args.index("-map") + 4], ["-map", "0:v:0", "-map", "1:a:0"])
        self.assertIn("aac", args)
        self.assertNotIn("-an", args)
        self.assertIn("-an", capture_args(CastOptions()))


class GainTest(unittest.TestCase):
    def test_gain(self):
        import array
        from winsharecast.infrastructure.audio import apply_gain
        pcm = array.array("h", [1000, -1000, 30000, -30000]).tobytes()
        out = array.array("h"); out.frombytes(apply_gain(pcm, 0.5))
        self.assertEqual(list(out), [500, -500, 15000, -15000])
        out = array.array("h"); out.frombytes(apply_gain(pcm, 1.5))
        self.assertEqual(list(out)[2:], [32767, -32768])
        self.assertEqual(apply_gain(pcm, 1.0), pcm)
        self.assertEqual(apply_gain(pcm, 0), bytes(len(pcm)))


class VodTest(unittest.TestCase):
    def test_playlist(self):
        job = VodHls(MediaSource("a.mkv"), 13.0, lambda *a: [], 6.0)
        try:
            text = job.playlist().decode()
            self.assertEqual(job.count, 3)
            self.assertIn("#EXT-X-PLAYLIST-TYPE:VOD", text)
            self.assertIn("#EXT-X-ENDLIST", text)
            self.assertIn("#EXTINF:1.000,\nseg00002.ts", text)
            self.assertIsNone(job.segment(5))
        finally:
            job.close()
        self.assertFalse(os.path.exists(job.dir))

    def test_vod_args(self):
        args = vod_hls_args(MediaInfo(duration=60, vcodec="hevc", acodec="aac"), "d", 5, 30.0, 6.0)
        self.assertEqual(args[args.index("-start_number") + 1], "5")
        self.assertEqual(args[args.index("-output_ts_offset") + 1], "30.000")
        self.assertIn("libx264", args)

    def test_chromecast_prefers_seekable_hls(self):
        labels = candidate_labels(Protocol.CHROMECAST, MediaSource("a.avi"), MediaInfo(duration=60, vcodec="mpeg4"), None)
        self.assertEqual(labels, ["hls", "fmp4"])


class SettingsTest(unittest.TestCase):
    def test_defaults(self):
        s = Settings()
        self.assertTrue(s.screen_audio)
        self.assertFalse(s.receiver_fullscreen)
        self.assertEqual(s.screen_volume, 100)
        self.assertFalse(s.airplay_hls)
        self.assertFalse(s.proxy_enabled)

    def test_proxy_validation(self):
        self.assertTrue(proxy.valid("127.0.0.1:7890"))
        self.assertTrue(proxy.valid("my-proxy.lan:8080"))
        self.assertFalse(proxy.valid("127.0.0.1"))
        self.assertFalse(proxy.valid("http//x:1"))

    def test_fullscreen_flag(self):
        self.assertIn("-fs", build_args("uxplay.exe", "PC", True))
        self.assertNotIn("-fs", build_args("uxplay.exe", "PC", False))


if __name__ == "__main__":
    unittest.main()
