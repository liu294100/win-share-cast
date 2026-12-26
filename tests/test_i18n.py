import json
import re
import unittest

from winsharecast.i18n import LANGUAGES, LOCALE_DIR, Translator


def load(lang):
    return json.loads((LOCALE_DIR / f"{lang}.json").read_text(encoding="utf-8"))


class I18nTest(unittest.TestCase):
    def test_all_locales_have_same_keys(self):
        base = set(load("en"))
        for lang in LANGUAGES:
            self.assertEqual(base, set(load(lang)), lang)

    def test_placeholders_match(self):
        en = load("en")
        for lang in LANGUAGES:
            data = load(lang)
            for key, value in en.items():
                self.assertEqual(set(re.findall(r"{(\w+)}", value)), set(re.findall(r"{(\w+)}", data[key])),
                                 f"{lang}:{key}")

    def test_format_and_fallback(self):
        tr = Translator("zh-CN")
        self.assertIn("3", tr.t("status.found", n=3))
        self.assertEqual(tr.t("missing.key"), "missing.key")
        tr.set_language("xx")
        self.assertEqual(tr.lang, "en")

    def test_all_error_keys_exist(self):
        keys = set(load("en"))
        import inspect
        from winsharecast.domain import errors
        src = inspect.getsource(errors)
        for key in re.findall(r'super\(\).__init__\("([\w.]+)"', src):
            self.assertIn(key, keys)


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
