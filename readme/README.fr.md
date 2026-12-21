<p align="center"><img src="../assets/logo.png" width="96" alt="WinShareCast"></p>

<h1 align="center">WinShareCast</h1>

<p align="center">Diffusion d'écran sans fil pour Windows — vers TV connectées, Apple TV, Mac et Chromecast.</p>

<p align="center"><a href="../README.md">English</a> | <a href="README.zh-CN.md">简体中文</a> | <a href="README.ja.md">日本語</a> | <a href="README.ko.md">한국어</a> | <b>Français</b> | <a href="README.de.md">Deutsch</a> | <a href="README.es.md">Español</a> | <a href="README.pt.md">Português</a> | <a href="README.it.md">Italiano</a> | <a href="README.ru.md">Русский</a> | <a href="README.ms.md">Bahasa Melayu</a> | <a href="README.th.md">ไทย</a></p>

<p align="center">
  <img alt="Windows" src="https://img.shields.io/badge/platform-Windows%2010%2F11-0078D6">
  <img alt="Python" src="https://img.shields.io/badge/python-3.10%2B-3776AB">
  <img alt="License" src="https://img.shields.io/badge/license-GPL--3.0-blue">
</p>

## Fonctionnalités

- Détection automatique des récepteurs du réseau local (SSDP + mDNS)
- DLNA / AirPlay / Google Cast / Miracast dans une seule app
- Interface sombre moderne, 12 langues
- Un seul `.exe` portable, ffmpeg inclus

## Protocoles pris en charge

| Protocole | Récepteurs | Latence |
|---|---|---|
| DLNA / UPnP | La plupart des TV connectées | 1–3 s |
| AirPlay | Apple TV, récepteur AirPlay macOS 12+ | 2–5 s |
| Google Cast | Chromecast, Android TV | 2–5 s |
| Miracast | TV avec duplication d'écran (panneau Caster de Windows) | < 0.5 s |

## Téléchargement

Récupérez `WinShareCast-x.y.z-windows-x64.zip` dans les [Releases](https://github.com/liu294100/win-share-cast/releases), décompressez et lancez `WinShareCast.exe`.

## Depuis les sources

```bat
git clone <repo-url> win-share-cast
cd win-share-cast
pip install -r requirements.txt
winget install Gyan.FFmpeg
python -m winsharecast
```

## Ligne de commande

```bat
python -m winsharecast scan
python -m winsharecast cast -d "Living Room" --quality hd --fps 30
python -m winsharecast cast -p dlna
python -m winsharecast cast --audio "Stereo Mix (Realtek(R) Audio)"
python -m winsharecast pair -d MacBook
python -m winsharecast --lang fr
```

## Remarques

- Autorisez l'app sur les **réseaux privés** dans le pare-feu Windows.
- Le son est désactivé par défaut ; activez *Mixage stéréo* ou installez VB-Cable puis `--audio`.
- AirPlay est du streaming vidéo, pas une vraie duplication ; lancez `pair` une fois pour Mac / Apple TV récents.
- Pour une latence minimale, utilisez Miracast.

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

## Compilation

Poussez un tag `vX.Y.Z` (égal à `__version__`) : GitHub Actions compile et publie la version Windows. En local : `release.bat`.

## Licence

[GPL-3.0](../LICENSE). Toute modification ou œuvre dérivée distribuée, y compris à usage commercial, doit aussi être publiée en open source sous GPL-3.0. ffmpeg inclus est sous GPL.
