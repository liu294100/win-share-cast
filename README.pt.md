<p align="center"><img src="assets/logo.png" width="96" alt="WinShareCast"></p>

<h1 align="center">WinShareCast</h1>

<p align="center">Transmissão de tela sem fio para Windows — para smart TVs, Apple TV, Mac e Chromecast.</p>

<p align="center">[English](README.md) | [简体中文](README.zh-CN.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Español](README.es.md) | **Português** | [Italiano](README.it.md) | [Русский](README.ru.md) | [Bahasa Melayu](README.ms.md) | [ไทย](README.th.md)</p>

<p align="center">
  <img alt="Windows" src="https://img.shields.io/badge/platform-Windows%2010%2F11-0078D6">
  <img alt="Python" src="https://img.shields.io/badge/python-3.10%2B-3776AB">
  <img alt="License" src="https://img.shields.io/badge/license-GPL--3.0-blue">
</p>

## Recursos

- Descobre receptores na rede local automaticamente (SSDP + mDNS)
- DLNA / AirPlay / Google Cast / Miracast em um só app
- Interface escura moderna, 12 idiomas
- Um único `.exe` portátil com ffmpeg incluído

## Protocolos suportados

| Protocolo | Receptores | Latência |
|---|---|---|
| DLNA / UPnP | A maioria das smart TVs | 1–3 s |
| AirPlay | Apple TV, receptor AirPlay do macOS 12+ | 2–5 s |
| Google Cast | Chromecast, Android TV | 2–5 s |
| Miracast | TVs com espelhamento de tela (painel Transmitir do Windows) | < 0.5 s |

## Download

Baixe `WinShareCast-x.y.z-windows-x64.zip` em [Releases](../../releases), descompacte e execute `WinShareCast.exe`.

## A partir do código-fonte

```bat
git clone <repo-url> win-share-cast
cd win-share-cast
pip install -r requirements.txt
winget install Gyan.FFmpeg
python -m winsharecast
```

## Linha de comando

```bat
python -m winsharecast scan
python -m winsharecast cast -d "Living Room" --quality hd --fps 30
python -m winsharecast cast -p dlna
python -m winsharecast cast --audio "Stereo Mix (Realtek(R) Audio)"
python -m winsharecast pair -d MacBook
python -m winsharecast --lang pt
```

## Observações

- Permita o app em **redes privadas** quando o Firewall do Windows pedir.
- O áudio vem desligado; ative *Mixagem estéreo* ou instale o VB-Cable e use `--audio`.
- AirPlay é streaming de vídeo, não espelhamento real; execute `pair` uma vez para Macs / Apple TVs novas.
- Para a menor latência use Miracast.

## Arquitetura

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

Envie uma tag `vX.Y.Z` (igual a `__version__`) e o GitHub Actions compila e publica a versão Windows. Localmente: `release.bat`.

## Licença

[GPL-3.0](LICENSE). Qualquer modificação ou obra derivada distribuída, inclusive para uso comercial, também deve ser publicada como código aberto sob GPL-3.0. O ffmpeg incluído é GPL.
