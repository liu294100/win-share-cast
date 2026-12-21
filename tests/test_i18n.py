import json
import unittest

from winsharecast.i18n import LANGUAGES, LOCALE_DIR, Translator


class I18nTest(unittest.TestCase):
    def test_all_locales_have_same_keys(self):
        base = set(json.loads((LOCALE_DIR / "en.json").read_text(encoding="utf-8")))
        for lang in LANGUAGES:
            keys = set(json.loads((LOCALE_DIR / f"{lang}.json").read_text(encoding="utf-8")))
            self.assertEqual(base, keys, lang)

    def test_format_and_fallback(self):
        tr = Translator("zh-CN")
        self.assertIn("3", tr.t("status.found", n=3))
        self.assertEqual(tr.t("missing.key"), "missing.key")
        tr.set_language("xx")
        self.assertEqual(tr.lang, "en")


class FfmpegArgsTest(unittest.TestCase):
    def test_bitrate(self):
        from winsharecast.domain import CastOptions
        from winsharecast.infrastructure.streaming.ffmpeg import capture_args
        args = capture_args(CastOptions(fps=24, quality="smooth"))
        self.assertIn("2M", args)
        self.assertIn("24", args)
        self.assertIn("-an", args)


if __name__ == "__main__":
    unittest.main()
