<p align="center"><img src="../assets/logo.png" width="96" alt="WinShareCast"></p>

<h1 align="center">WinShareCast</h1>

<p align="center">แคสต์หน้าจอไร้สายสำหรับ Windows — ไปยังสมาร์ททีวี, Apple TV, Mac และ Chromecast</p>

<p align="center"><a href="../README.md">English</a> | <a href="README.zh-CN.md">简体中文</a> | <a href="README.ja.md">日本語</a> | <a href="README.ko.md">한국어</a> | <a href="README.fr.md">Français</a> | <a href="README.de.md">Deutsch</a> | <a href="README.es.md">Español</a> | <a href="README.pt.md">Português</a> | <a href="README.it.md">Italiano</a> | <a href="README.ru.md">Русский</a> | <a href="README.ms.md">Bahasa Melayu</a> | <b>ไทย</b></p>

<p align="center">
  <img alt="Windows" src="https://img.shields.io/badge/platform-Windows%2010%2F11-0078D6">
  <img alt="Python" src="https://img.shields.io/badge/python-3.10%2B-3776AB">
  <img alt="License" src="https://img.shields.io/badge/license-GPL--3.0-blue">
</p>

## คุณสมบัติ

- ค้นหาตัวรับในเครือข่ายอัตโนมัติ (SSDP + mDNS)
- รองรับ DLNA / AirPlay / Google Cast / Miracast ในแอปเดียว
- GUI ธีมมืดทันสมัย รองรับ 12 ภาษา
- ไฟล์ `.exe` พกพาไฟล์เดียว รวม ffmpeg

## โปรโตคอลที่รองรับ

| โปรโตคอล | ตัวรับ | ความหน่วง |
|---|---|---|
| DLNA / UPnP | สมาร์ททีวีส่วนใหญ่ | 1–3 s |
| AirPlay | Apple TV, ตัวรับ AirPlay บน macOS 12+ | 2–5 s |
| Google Cast | Chromecast, Android TV | 2–5 s |
| Miracast | ทีวีที่รองรับการสะท้อนหน้าจอ (ใช้แผงแคสต์ของ Windows) | < 0.5 s |

## แคสต์วิดีโอ ลิงก์ และ m3u8

แคสต์วิดีโอในเครื่อง (mp4/mkv/avi…) ลิงก์เว็บ และสตรีม m3u8 แอปจะเลือกรูปแบบที่เหมาะกับแต่ละอุปกรณ์และแปลงไฟล์เฉพาะเมื่อจำเป็น หยุดชั่วคราว เลื่อน และปรับเสียงได้จากพีซี

## รับสัญญาณ (โทรศัพท์ → พีซี)

| ต้นทาง | วิธี | เอนจิน |
|---|---|---|
| สะท้อนหน้าจอ iPhone / iPad | ศูนย์ควบคุม → การสะท้อนหน้าจอ | UxPlay |
| แอป Android และ iOS (Bilibili, iQiyi, YouTube…) | แตะไอคอนแคสต์ในแอป (DLNA) | DLNA renderer + mpv |
| สะท้อนหน้าจอ Android | ดีบักผ่าน USB หรือ Wi-Fi | scrcpy |
| จอไร้สาย Android | “ฉายไปยังพีซีเครื่องนี้” ของ Windows | Miracast |

> การสะท้อนจอ iPhone ต้องใช้ Apple Bonjour (ติดตั้งพร้อม iTunes หรือ “Bonjour Print Services for Windows”) ไม่สามารถรับ Google Cast ได้เพราะ Google ไม่เปิดเผยโปรโตคอลฝั่งรับ

## ดาวน์โหลด

ดาวน์โหลด `WinShareCast-x.y.z-windows-x64.zip` จาก [Releases](https://github.com/liu294100/win-share-cast/releases) แตกไฟล์แล้วเรียกใช้ `WinShareCast.exe`

## รันจากซอร์สโค้ด

```bat
git clone <repo-url> win-share-cast
cd win-share-cast
run.bat
```

## บรรทัดคำสั่ง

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
python -m winsharecast --lang th
```

## หมายเหตุ

- อนุญาตแอปบน **เครือข่ายส่วนตัว** เมื่อ Windows Firewall ถาม
- เสียงปิดไว้โดยค่าเริ่มต้น เปิด *Stereo Mix* หรือติดตั้ง VB-Cable แล้วใช้ `--audio`
- AirPlay เป็นการสตรีมวิดีโอ ไม่ใช่การสะท้อนจอจริง สำหรับ Mac / Apple TV รุ่นใหม่ให้รัน `pair` หนึ่งครั้ง
- หากต้องการความหน่วงต่ำสุดให้ใช้ Miracast

## สถาปัตยกรรม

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

## การบิลด์

พุชแท็ก `vX.Y.Z` (ตรงกับ `__version__`) แล้ว GitHub Actions จะบิลด์และเผยแพร่รุ่น Windows ให้ ภายในเครื่อง: `release.bat`

## สัญญาอนุญาต

[GPL-3.0](../LICENSE) การแก้ไขหรืองานดัดแปลงใดๆ ที่เผยแพร่ รวมถึงการใช้เชิงพาณิชย์ ต้องเปิดซอร์สภายใต้ GPL-3.0 ด้วย ffmpeg ที่รวมมาเป็น GPL
