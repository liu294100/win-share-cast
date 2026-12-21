<p align="center"><img src="../assets/logo.png" width="96" alt="WinShareCast"></p>

<h1 align="center">WinShareCast</h1>

<p align="center">Windows용 무선 화면 전송 — 스마트 TV, Apple TV, Mac, Chromecast로.</p>

<p align="center"><a href="../README.md">English</a> | <a href="README.zh-CN.md">简体中文</a> | <a href="README.ja.md">日本語</a> | <b>한국어</b> | <a href="README.fr.md">Français</a> | <a href="README.de.md">Deutsch</a> | <a href="README.es.md">Español</a> | <a href="README.pt.md">Português</a> | <a href="README.it.md">Italiano</a> | <a href="README.ru.md">Русский</a> | <a href="README.ms.md">Bahasa Melayu</a> | <a href="README.th.md">ไทย</a></p>

<p align="center">
  <img alt="Windows" src="https://img.shields.io/badge/platform-Windows%2010%2F11-0078D6">
  <img alt="Python" src="https://img.shields.io/badge/python-3.10%2B-3776AB">
  <img alt="License" src="https://img.shields.io/badge/license-GPL--3.0-blue">
</p>

## 기능

- LAN의 수신기 자동 검색(SSDP + mDNS)
- DLNA / AirPlay / Google Cast / Miracast를 하나의 앱에서
- 모던 다크 GUI, 12개 언어
- 단일 포터블 `.exe`, ffmpeg 포함

## 지원 프로토콜

| 프로토콜 | 수신기 | 지연 |
|---|---|---|
| DLNA / UPnP | 대부분의 스마트 TV | 1–3 s |
| AirPlay | Apple TV, macOS 12+ AirPlay 수신기 | 2–5 s |
| Google Cast | Chromecast, Android TV | 2–5 s |
| Miracast | 화면 미러링 지원 TV(Windows 전송 패널 사용) | < 0.5 s |

## 다운로드

[Releases](https://github.com/liu294100/win-share-cast/releases)에서 `WinShareCast-x.y.z-windows-x64.zip`을 받아 압축을 풀고 `WinShareCast.exe`를 실행하세요.

## 소스에서 실행

```bat
git clone <repo-url> win-share-cast
cd win-share-cast
pip install -r requirements.txt
winget install Gyan.FFmpeg
python -m winsharecast
```

## 명령줄

```bat
python -m winsharecast scan
python -m winsharecast cast -d "Living Room" --quality hd --fps 30
python -m winsharecast cast -p dlna
python -m winsharecast cast --audio "Stereo Mix (Realtek(R) Audio)"
python -m winsharecast pair -d MacBook
python -m winsharecast --lang ko
```

## 참고

- Windows 방화벽이 물으면 **개인 네트워크**를 허용하세요.
- 오디오는 기본적으로 꺼져 있습니다. 스테레오 믹스를 켜거나 VB-Cable 설치 후 `--audio`를 지정하세요.
- AirPlay는 미러링이 아닌 동영상 스트리밍입니다. Mac/신형 Apple TV는 먼저 `pair`를 실행하세요.
- 최저 지연은 Miracast를 사용하세요.

## 아키텍처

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

## 빌드

`__version__`과 같은 `vX.Y.Z` 태그를 푸시하면 GitHub Actions가 Windows 릴리스를 빌드·게시합니다. 로컬: `release.bat`.

## 라이선스

[GPL-3.0](../LICENSE). 상업적 사용을 포함해 배포되는 모든 수정본·파생물은 GPL-3.0으로 공개해야 합니다. 포함된 ffmpeg도 GPL입니다.
