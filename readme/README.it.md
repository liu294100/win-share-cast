<p align="center"><img src="../assets/logo.png" width="96" alt="WinShareCast"></p>

<h1 align="center">WinShareCast</h1>

<p align="center">Trasmissione wireless dello schermo per Windows — su smart TV, Apple TV, Mac e Chromecast.</p>

<p align="center"><a href="../README.md">English</a> | <a href="README.zh-CN.md">简体中文</a> | <a href="README.ja.md">日本語</a> | <a href="README.ko.md">한국어</a> | <a href="README.fr.md">Français</a> | <a href="README.de.md">Deutsch</a> | <a href="README.es.md">Español</a> | <a href="README.pt.md">Português</a> | <b>Italiano</b> | <a href="README.ru.md">Русский</a> | <a href="README.ms.md">Bahasa Melayu</a> | <a href="README.th.md">ไทย</a></p>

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

## Trasmissione di video, link e m3u8

Trasmetti video locali (mp4/mkv/avi…), link web e flussi m3u8; l'app sceglie il formato migliore per ogni dispositivo e transcodifica solo se necessario. Pausa, ricerca e volume dal PC.

## Ricezione (telefono → PC)

| Origine | Come | Motore |
|---|---|---|
| Mirroring schermo iPhone / iPad | Centro di Controllo → Duplica schermo | UxPlay |
| App Android e iOS (Bilibili, iQiyi, YouTube…) | Icona di trasmissione nell'app (DLNA) | DLNA renderer + mpv |
| Mirroring schermo Android | Debug USB o Wi-Fi | scrcpy |
| Display wireless Android | «Proiezione su questo PC» di Windows | Miracast |

> Il mirroring iPhone richiede Apple Bonjour (installato con iTunes o «Bonjour Print Services for Windows»). La ricezione Google Cast non è possibile: Google non pubblica il protocollo del ricevitore.

## Download

Scarica `WinShareCast-x.y.z-windows-x64.zip` da [Releases](https://github.com/liu294100/win-share-cast/releases), estrai ed esegui `WinShareCast.exe`.

## Dal codice sorgente

```bat
git clone <repo-url> win-share-cast
cd win-share-cast
run.bat
```

## Riga di comando

```bat
python -m winsharecast scan
python -m winsharecast cast -d "Living Room" --quality hd --fps 30
python -m winsharecast cast -p dlna
python -m winsharecast cast --audio "Stereo Mix (Realtek(R) Audio)"
python -m winsharecast pair -d MacBook
python -m winsharecast play "D:\Movies\film.mkv" -d "Living Room"
python -m winsharecast play https://example.com/live/index.m3u8
python -m winsharecast receive airplay -n "My PC"
python -m winsharecast receive dlna
python -m winsharecast receive android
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
├── application/       # use cases: DiscoveryService, CastService, MediaService, ReceiveService
├── infrastructure/
│   ├── discovery/     # SSDP (DLNA), mDNS (AirPlay, Google Cast)
│   ├── streaming/     # ffmpeg screen capture + HTTP stream server
│   ├── media/         # ffprobe, transcoding profiles, range-capable media server
│   ├── casters/       # dlna / airplay / chromecast / miracast
│   ├── receivers/     # UxPlay, DLNA renderer (mpv), scrcpy/adb, Miracast
│   └── settings.py    # %APPDATA%\WinShareCast\settings.json
├── i18n/locales/      # 12 JSON translation files
└── presentation/
    ├── cli.py
    └── gui/           # customtkinter: theme, widgets, app
```

## Build

Esegui il push di un tag `vX.Y.Z` (uguale a `__version__`) e GitHub Actions compila e pubblica la release Windows. In locale: `release.bat`.

## Licenza

[GPL-3.0](../LICENSE). Qualsiasi modifica o opera derivata distribuita, anche per uso commerciale, deve essere rilasciata open source sotto GPL-3.0. L'ffmpeg incluso è GPL.
