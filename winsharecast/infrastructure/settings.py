"""Persisted user settings (%APPDATA%/WinShareCast/settings.json)."""
import json
from dataclasses import asdict, dataclass

from .paths import config_dir

_FILE = config_dir() / "settings.json"


@dataclass
class Settings:
    language: str = ""
    quality: str = "hd"
    fps: int = 30
    audio_device: str = ""
    receiver_name: str = ""

    @classmethod
    def load(cls) -> "Settings":
        try:
            data = json.loads(_FILE.read_text(encoding="utf-8"))
            return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})
        except Exception:
            return cls()

    def save(self) -> None:
        _FILE.write_text(json.dumps(asdict(self), ensure_ascii=False, indent=2), encoding="utf-8")
