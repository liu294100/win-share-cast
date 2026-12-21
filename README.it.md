<p align="center"><img src="assets/logo.png" width="96" alt="WinShareCast"></p>

<h1 align="center">WinShareCast</h1>

<p align="center">Trasmissione wireless dello schermo per Windows — su smart TV, Apple TV, Mac e Chromecast.</p>

<p align="center">[English](README.md) | [简体中文](README.zh-CN.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Español](README.es.md) | [Português](README.pt.md) | **Italiano** | [Русский](README.ru.md) | [Bahasa Melayu](README.ms.md) | [ไทย](README.th.md)</p>

<p align="center">
  <img alt="Windows" src="https://img.shields.io/badge/platform-Windows%2010%2F11-0078D6">
  <img alt="Python" src="https://img.shields.io/badge/python-3.10%2B-3776AB">
  <img alt="License" src="https://img.shields.io/badge/license-GPL--3.0-blue">
</p>

## Funzionalità

- Rileva automaticamente i ricevitori in rete locale (SSDP + mDNS)
- DLNA / AirPlay / Google Cast / Miracast in un'unica app
- Interfaccia scura moderna, 12 lingue
- Un solo `.exe` portatile, ffmpeg incluso

## Protocolli supportati

| Protocollo | Ricevitori | Latenza |
|---|---|---|
| DLNA / UPnP | La maggior parte delle smart TV | 1–3 s |
| AirPlay | Apple TV, ricevitore AirPlay di macOS 12+ | 2–5 s |
| Google Cast | Chromecast, Android TV | 2–5 s |
| Miracast | TV con mirroring dello schermo (pannello Trasmetti di Windows) | < 0.5 s |

## Download

Scarica `WinShareCast-x.y.z-windows-x64.zip` da [Releases](../../releases), estrai ed esegui `WinShareCast.exe`.

## Dal codice sorgente

```bat
git clone <repo-url> win-share-cast
cd win-share-cast
pip install -r requirements.txt
winget install Gyan.FFmpeg
python -m winsharecast
```

## Riga di comando

```bat
python -m winsharecast scan
python -m winsharecast cast -d "Living Room" --quality hd --fps 30
python -m winsharecast cast -p dlna
python -m winsharecast cast --audio "Stereo Mix (Realtek(R) Audio)"
python -m winsharecast pair -d MacBook
python -m winsharecast --lang it
```

## Note

- Consenti l'app sulle **reti private** quando richiesto dal Firewall di Windows.
- L'audio è disattivato per impostazione predefinita; abilita *Missaggio stereo* o installa VB-Cable e usa `--audio`.
- AirPlay è streaming video, non vero mirroring; esegui `pair` una volta per Mac / nuove Apple TV.
- Per la latenza minima usa Miracast.

## Architettura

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

Esegui il push di un tag `vX.Y.Z` (uguale a `__version__`) e GitHub Actions compila e pubblica la release Windows. In locale: `release.bat`.

## Licenza

[GPL-3.0](LICENSE). Qualsiasi modifica o opera derivata distribuita, anche per uso commerciale, deve essere rilasciata open source sotto GPL-3.0. L'ffmpeg incluso è GPL.
