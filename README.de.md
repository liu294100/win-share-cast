<p align="center"><img src="assets/logo.png" width="96" alt="WinShareCast"></p>

<h1 align="center">WinShareCast</h1>

<p align="center">Kabellose Bildschirmübertragung für Windows — auf Smart-TVs, Apple TV, Mac und Chromecast.</p>

<p align="center">[English](README.md) | [简体中文](README.zh-CN.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Français](README.fr.md) | **Deutsch** | [Español](README.es.md) | [Português](README.pt.md) | [Italiano](README.it.md) | [Русский](README.ru.md) | [Bahasa Melayu](README.ms.md) | [ไทย](README.th.md)</p>

<p align="center">
  <img alt="Windows" src="https://img.shields.io/badge/platform-Windows%2010%2F11-0078D6">
  <img alt="Python" src="https://img.shields.io/badge/python-3.10%2B-3776AB">
  <img alt="License" src="https://img.shields.io/badge/license-GPL--3.0-blue">
</p>

## Funktionen

- Findet Empfänger im LAN automatisch (SSDP + mDNS)
- DLNA / AirPlay / Google Cast / Miracast in einer App
- Moderne dunkle Oberfläche, 12 Sprachen
- Eine portable `.exe`, ffmpeg enthalten

## Unterstützte Protokolle

| Protokoll | Empfänger | Latenz |
|---|---|---|
| DLNA / UPnP | Die meisten Smart-TVs | 1–3 s |
| AirPlay | Apple TV, macOS 12+ AirPlay-Empfänger | 2–5 s |
| Google Cast | Chromecast, Android TV | 2–5 s |
| Miracast | TVs mit Bildschirmspiegelung (Windows-Übertragungsbereich) | < 0.5 s |

## Download

Lade `WinShareCast-x.y.z-windows-x64.zip` unter [Releases](../../releases), entpacke es und starte `WinShareCast.exe`.

## Aus dem Quellcode

```bat
git clone <repo-url> win-share-cast
cd win-share-cast
pip install -r requirements.txt
winget install Gyan.FFmpeg
python -m winsharecast
```

## Kommandozeile

```bat
python -m winsharecast scan
python -m winsharecast cast -d "Living Room" --quality hd --fps 30
python -m winsharecast cast -p dlna
python -m winsharecast cast --audio "Stereo Mix (Realtek(R) Audio)"
python -m winsharecast pair -d MacBook
python -m winsharecast --lang de
```

## Hinweise

- Erlaube die App in der Windows-Firewall für **private Netzwerke**.
- Ton ist standardmäßig aus; *Stereomix* aktivieren oder VB-Cable installieren und `--audio` angeben.
- AirPlay ist Videostreaming, keine echte Spiegelung; für Macs / neue Apple TVs einmal `pair` ausführen.
- Für minimale Latenz Miracast verwenden.

## Architektur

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

Ein Tag `vX.Y.Z` (gleich `__version__`) pushen – GitHub Actions baut und veröffentlicht das Windows-Release. Lokal: `release.bat`.

## Lizenz

[GPL-3.0](LICENSE). Jede verbreitete Änderung oder abgeleitete Arbeit – auch kommerziell – muss ebenfalls unter GPL-3.0 quelloffen veröffentlicht werden. Das enthaltene ffmpeg steht unter GPL.
