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
    monitor: int = 0
    screen_audio: bool = True           # send the PC's sound along with the screen
    receiver_fullscreen: bool = False   # iPhone mirroring opens in a window (Alt+Enter toggles)
    screen_volume: int = 100
    airplay_hls: bool = False          # YouTube AirPlay: PC fetches the video itself (UxPlay -hls)           # 0-150 %, applied to the PC sound sent with the screen
    proxy_enabled: bool = False         # used by YouTube-in-AirPlay, mpv and remote video sources
    proxy: str = "127.0.0.1:7890"

    @classmethod
    def load(cls) -> "Settings":
        try:
            data = json.loads(_FILE.read_text(encoding="utf-8"))
            return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})
        except Exception:
            return cls()

    def save(self) -> None:
        _FILE.write_text(json.dumps(asdict(self), ensure_ascii=False, indent=2), encoding="utf-8")
