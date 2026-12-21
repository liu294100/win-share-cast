<p align="center"><img src="assets/logo.png" width="96" alt="WinShareCast"></p>

<h1 align="center">WinShareCast</h1>

<p align="center">Transmisión inalámbrica de pantalla para Windows — a smart TV, Apple TV, Mac y Chromecast.</p>

<p align="center">[English](README.md) | [简体中文](README.zh-CN.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | **Español** | [Português](README.pt.md) | [Italiano](README.it.md) | [Русский](README.ru.md) | [Bahasa Melayu](README.ms.md) | [ไทย](README.th.md)</p>

<p align="center">
  <img alt="Windows" src="https://img.shields.io/badge/platform-Windows%2010%2F11-0078D6">
  <img alt="Python" src="https://img.shields.io/badge/python-3.10%2B-3776AB">
  <img alt="License" src="https://img.shields.io/badge/license-GPL--3.0-blue">
</p>

## Características

- Descubre receptores en la red local automáticamente (SSDP + mDNS)
- DLNA / AirPlay / Google Cast / Miracast en una sola app
- Interfaz oscura moderna, 12 idiomas
- Un único `.exe` portátil con ffmpeg incluido

## Protocolos compatibles

| Protocolo | Receptores | Latencia |
|---|---|---|
| DLNA / UPnP | La mayoría de smart TV | 1–3 s |
| AirPlay | Apple TV, receptor AirPlay de macOS 12+ | 2–5 s |
| Google Cast | Chromecast, Android TV | 2–5 s |
| Miracast | TV con duplicación de pantalla (panel Transmitir de Windows) | < 0.5 s |

## Descarga

Descarga `WinShareCast-x.y.z-windows-x64.zip` en [Releases](../../releases), descomprime y ejecuta `WinShareCast.exe`.

## Desde el código fuente

```bat
git clone <repo-url> win-share-cast
cd win-share-cast
pip install -r requirements.txt
winget install Gyan.FFmpeg
python -m winsharecast
```

## Línea de comandos

```bat
python -m winsharecast scan
python -m winsharecast cast -d "Living Room" --quality hd --fps 30
python -m winsharecast cast -p dlna
python -m winsharecast cast --audio "Stereo Mix (Realtek(R) Audio)"
python -m winsharecast pair -d MacBook
python -m winsharecast --lang es
```

## Notas

- Permite la app en **redes privadas** cuando lo pida el Firewall de Windows.
- El audio está desactivado por defecto; activa *Mezcla estéreo* o instala VB-Cable y usa `--audio`.
- AirPlay es streaming de vídeo, no duplicación real; ejecuta `pair` una vez para Mac / Apple TV nuevos.
- Para la menor latencia usa Miracast.

## Arquitectura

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

## Compilación

Sube una etiqueta `vX.Y.Z` (igual a `__version__`) y GitHub Actions compila y publica la versión de Windows. En local: `release.bat`.

## Licencia

[GPL-3.0](LICENSE). Cualquier modificación u obra derivada distribuida, incluido el uso comercial, debe publicarse también como código abierto bajo GPL-3.0. El ffmpeg incluido es GPL.
