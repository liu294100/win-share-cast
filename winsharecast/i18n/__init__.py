"""Lightweight JSON based translations."""
import json
import locale
from pathlib import Path

LOCALE_DIR = Path(__file__).with_name("locales")

LANGUAGES = {
    "en": "English", "zh-CN": "简体中文", "ja": "日本語", "ko": "한국어",
    "fr": "Français", "de": "Deutsch", "es": "Español", "pt": "Português",
    "it": "Italiano", "ru": "Русский", "ms": "Bahasa Melayu", "th": "ไทย",
}
DEFAULT = "en"


def detect_system_language() -> str:
    try:
        import ctypes
        name = locale.windows_locale.get(ctypes.windll.kernel32.GetUserDefaultUILanguage(), "")
    except Exception:
        name = locale.getlocale()[0] or ""
    name = name.replace("_", "-")
    if name.lower().startswith("zh"):
        return "zh-CN"
    short = name.split("-")[0].lower()
    return short if short in LANGUAGES else DEFAULT


class Translator:
    def __init__(self, lang: str | None = None):
        self._fallback = self._load(DEFAULT)
        self.set_language(lang or detect_system_language())

    @staticmethod
    def _load(lang: str) -> dict:
        try:
            return json.loads((LOCALE_DIR / f"{lang}.json").read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}

    def set_language(self, lang: str) -> None:
        self.lang = lang if lang in LANGUAGES else DEFAULT
        self._strings = self._load(self.lang)

    def t(self, key: str, **params) -> str:
        text = self._strings.get(key) or self._fallback.get(key) or key
        try:
            return text.format(**params) if params else text
        except (KeyError, IndexError):
            return text


_translator = Translator()


def get_translator() -> Translator:
    return _translator


def t(key: str, **params) -> str:
    return _translator.t(key, **params)
