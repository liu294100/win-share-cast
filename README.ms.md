<p align="center"><img src="assets/logo.png" width="96" alt="WinShareCast"></p>

<h1 align="center">WinShareCast</h1>

<p align="center">Pancaran skrin tanpa wayar untuk Windows — ke TV pintar, Apple TV, Mac dan Chromecast.</p>

<p align="center">[English](README.md) | [简体中文](README.zh-CN.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Español](README.es.md) | [Português](README.pt.md) | [Italiano](README.it.md) | [Русский](README.ru.md) | **Bahasa Melayu** | [ไทย](README.th.md)</p>

<p align="center">
  <img alt="Windows" src="https://img.shields.io/badge/platform-Windows%2010%2F11-0078D6">
  <img alt="Python" src="https://img.shields.io/badge/python-3.10%2B-3776AB">
  <img alt="License" src="https://img.shields.io/badge/license-GPL--3.0-blue">
</p>

## Ciri-ciri

- Mengesan penerima dalam LAN secara automatik (SSDP + mDNS)
- DLNA / AirPlay / Google Cast / Miracast dalam satu aplikasi
- GUI gelap moden, 12 bahasa
- Satu `.exe` mudah alih, ffmpeg disertakan

## Protokol disokong

| Protokol | Penerima | Kependaman |
|---|---|---|
| DLNA / UPnP | Kebanyakan TV pintar | 1–3 s |
| AirPlay | Apple TV, Penerima AirPlay macOS 12+ | 2–5 s |
| Google Cast | Chromecast, Android TV | 2–5 s |
| Miracast | TV dengan pencerminan skrin (panel Pancar Windows) | < 0.5 s |

## Muat turun

Muat turun `WinShareCast-x.y.z-windows-x64.zip` dari [Releases](../../releases), nyahzip dan jalankan `WinShareCast.exe`.

## Jalankan dari sumber

```bat
git clone <repo-url> win-share-cast
cd win-share-cast
pip install -r requirements.txt
winget install Gyan.FFmpeg
python -m winsharecast
```

## Baris arahan

```bat
python -m winsharecast scan
python -m winsharecast cast -d "Living Room" --quality hd --fps 30
python -m winsharecast cast -p dlna
python -m winsharecast cast --audio "Stereo Mix (Realtek(R) Audio)"
python -m winsharecast pair -d MacBook
python -m winsharecast --lang ms
```

## Nota

- Benarkan aplikasi pada **rangkaian peribadi** apabila Windows Firewall bertanya.
- Audio dimatikan secara lalai; dayakan *Stereo Mix* atau pasang VB-Cable dan gunakan `--audio`.
- AirPlay ialah penstriman video, bukan pencerminan sebenar; jalankan `pair` sekali untuk Mac / Apple TV baharu.
- Untuk kependaman terendah gunakan Miracast.

## Seni bina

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

## Bina

Tolak tag `vX.Y.Z` (sama dengan `__version__`) dan GitHub Actions akan membina serta menerbitkan keluaran Windows. Secara setempat: `release.bat`.

## Lesen

[GPL-3.0](LICENSE). Sebarang pengubahsuaian atau karya terbitan yang diedarkan, termasuk penggunaan komersial, mesti juga dikeluarkan sebagai sumber terbuka di bawah GPL-3.0. ffmpeg yang disertakan berlesen GPL.
