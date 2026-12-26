<p align="center"><img src="../assets/logo.png" width="96" alt="WinShareCast"></p>

<h1 align="center">WinShareCast</h1>

<p align="center">Pancaran skrin tanpa wayar untuk Windows — ke TV pintar, Apple TV, Mac dan Chromecast.</p>

<p align="center"><a href="../README.md">English</a> | <a href="README.zh-CN.md">简体中文</a> | <a href="README.ja.md">日本語</a> | <a href="README.ko.md">한국어</a> | <a href="README.fr.md">Français</a> | <a href="README.de.md">Deutsch</a> | <a href="README.es.md">Español</a> | <a href="README.pt.md">Português</a> | <a href="README.it.md">Italiano</a> | <a href="README.ru.md">Русский</a> | <b>Bahasa Melayu</b> | <a href="README.th.md">ไทย</a></p>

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

## Pancaran video, pautan & m3u8

Pancarkan video setempat (mp4/mkv/avi…), pautan web dan strim m3u8; aplikasi memilih format terbaik untuk setiap peranti dan hanya menukar kod apabila perlu. Jeda, cari dan kelantangan dari PC.

## Terima (telefon → PC)

| Sumber | Cara | Enjin |
|---|---|---|
| Pencerminan skrin iPhone / iPad | Pusat Kawalan → Pencerminan Skrin | UxPlay |
| Apl Android & iOS (Bilibili, iQiyi, YouTube…) | Ikon pancar dalam apl (DLNA) | DLNA renderer + mpv |
| Pencerminan skrin Android | Nyahpepijat USB atau Wi-Fi | scrcpy |
| Paparan wayarles Android | Windows “Memproyeksi ke PC ini” | Miracast |

> Pencerminan iPhone memerlukan Apple Bonjour (dipasang bersama iTunes atau “Bonjour Print Services for Windows”). Penerimaan Google Cast tidak boleh dilakukan kerana Google tidak menerbitkan protokol penerima.

## Muat turun

Muat turun `WinShareCast-x.y.z-windows-x64.zip` dari [Releases](https://github.com/liu294100/win-share-cast/releases), nyahzip dan jalankan `WinShareCast.exe`.

## Jalankan dari sumber

```bat
git clone <repo-url> win-share-cast
cd win-share-cast
run.bat
```

## Baris arahan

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

## Bina

Tolak tag `vX.Y.Z` (sama dengan `__version__`) dan GitHub Actions akan membina serta menerbitkan keluaran Windows. Secara setempat: `release.bat`.

## Lesen

[GPL-3.0](../LICENSE). Sebarang pengubahsuaian atau karya terbitan yang diedarkan, termasuk penggunaan komersial, mesti juga dikeluarkan sebagai sumber terbuka di bawah GPL-3.0. ffmpeg yang disertakan berlesen GPL.
