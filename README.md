<p align="center"><img src="assets/logo.png" width="96" alt="WinShareCast"></p>

<h1 align="center">WinShareCast</h1>

<p align="center">Wireless screen casting for Windows — cast to smart TVs, Apple TV, Mac and Chromecast.</p>

<p align="center"><b>English</b> | <a href="readme/README.zh-CN.md">简体中文</a> | <a href="readme/README.ja.md">日本語</a> | <a href="readme/README.ko.md">한국어</a> | <a href="readme/README.fr.md">Français</a> | <a href="readme/README.de.md">Deutsch</a> | <a href="readme/README.es.md">Español</a> | <a href="readme/README.pt.md">Português</a> | <a href="readme/README.it.md">Italiano</a> | <a href="readme/README.ru.md">Русский</a> | <a href="readme/README.ms.md">Bahasa Melayu</a> | <a href="readme/README.th.md">ไทย</a></p>

<p align="center">
  <img alt="Windows" src="https://img.shields.io/badge/platform-Windows%2010%2F11-0078D6">
  <img alt="Python" src="https://img.shields.io/badge/python-3.10%2B-3776AB">
  <img alt="License" src="https://img.shields.io/badge/license-GPL--3.0-blue">
</p>

## Features

- Auto-discovers receivers on your LAN (SSDP + mDNS)
- DLNA / AirPlay / Google Cast / Miracast in one app
- Modern dark GUI, 12 languages
- Single portable `.exe`, ffmpeg bundled

## Supported protocols

| Protocol | Receivers | Latency |
|---|---|---|
| DLNA / UPnP | Most smart TVs | 1–3 s |
| AirPlay | Apple TV, macOS 12+ AirPlay Receiver | 2–5 s |
| Google Cast | Chromecast, Android TV | 2–5 s |
| Miracast | TVs with screen mirroring (uses Windows Cast panel) | < 0.5 s |

## Download

Grab `WinShareCast-x.y.z-windows-x64.zip` from [Releases](https://github.com/liu294100/win-share-cast/releases), unzip and run `WinShareCast.exe`.

## Run from source

```bat
git clone <repo-url> win-share-cast
cd win-share-cast
pip install -r requirements.txt
winget install Gyan.FFmpeg
python -m winsharecast
```

## Command line

```bat
python -m winsharecast scan
python -m winsharecast cast -d "Living Room" --quality hd --fps 30
python -m winsharecast cast -p dlna
python -m winsharecast cast --audio "Stereo Mix (Realtek(R) Audio)"
python -m winsharecast pair -d MacBook
python -m winsharecast --lang en
```

## Notes

- Allow the app on **private networks** when Windows Firewall asks.
- Audio is off by default; enable *Stereo Mix* or install VB-Cable and pass `--audio`.
- AirPlay is video streaming, not true mirroring; run `pair` once for Macs / new Apple TVs.
- For the lowest latency use Miracast.

## Architecture

```
winsharecast/
├── domain/            # models, ports (interfaces), errors — no I/O
├── application/       # use cases: DiscoveryService, CastService
├── infrastructure/
│   ├── discovery/     # SSDP (DLNA), mDNS (AirPlay, Google Cast)
│   ├── streaming/     # ffmpeg screen capture + HTTP stream server
│   ├── casters/       # dlna / airplay / chromecast / miracast
│   └── settings.py    # %APPDATA%\WinShareCast\settings.json
├── i18n/locales/      # 12 JSON translation files
└── presentation/
    ├── cli.py
    └── gui/           # customtkinter: theme, widgets, app
```

## Build

Push a tag `vX.Y.Z` (matching `__version__`) and GitHub Actions builds and publishes the Windows release. Locally: `release.bat`.

## License

[GPL-3.0](LICENSE). Any distributed modification or derivative work — including commercial use — must also be released as open source under GPL-3.0. Bundled ffmpeg is GPL-licensed.
