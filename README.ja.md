<p align="center"><img src="assets/logo.png" width="96" alt="WinShareCast"></p>

<h1 align="center">WinShareCast</h1>

<p align="center">Windows 向けワイヤレス画面キャスト — スマートテレビ、Apple TV、Mac、Chromecast へ。</p>

<p align="center">[English](README.md) | [简体中文](README.zh-CN.md) | **日本語** | [한국어](README.ko.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Español](README.es.md) | [Português](README.pt.md) | [Italiano](README.it.md) | [Русский](README.ru.md) | [Bahasa Melayu](README.ms.md) | [ไทย](README.th.md)</p>

<p align="center">
  <img alt="Windows" src="https://img.shields.io/badge/platform-Windows%2010%2F11-0078D6">
  <img alt="Python" src="https://img.shields.io/badge/python-3.10%2B-3776AB">
  <img alt="License" src="https://img.shields.io/badge/license-GPL--3.0-blue">
</p>

## 機能

- LAN 上の受信機を自動検出（SSDP + mDNS）
- DLNA / AirPlay / Google Cast / Miracast を 1 つのアプリで
- モダンなダーク GUI、12 言語対応
- 単一のポータブル `.exe`、ffmpeg 同梱

## 対応プロトコル

| プロトコル | 受信機 | 遅延 |
|---|---|---|
| DLNA / UPnP | ほとんどのスマートテレビ | 1–3 s |
| AirPlay | Apple TV、macOS 12+ AirPlay レシーバー | 2–5 s |
| Google Cast | Chromecast、Android TV | 2–5 s |
| Miracast | 画面ミラーリング対応テレビ（Windows のキャストパネルを使用） | < 0.5 s |

## ダウンロード

[Releases](../../releases) から `WinShareCast-x.y.z-windows-x64.zip` を取得し、解凍して `WinShareCast.exe` を実行します。

## ソースから実行

```bat
git clone <repo-url> win-share-cast
cd win-share-cast
pip install -r requirements.txt
winget install Gyan.FFmpeg
python -m winsharecast
```

## コマンドライン

```bat
python -m winsharecast scan
python -m winsharecast cast -d "Living Room" --quality hd --fps 30
python -m winsharecast cast -p dlna
python -m winsharecast cast --audio "Stereo Mix (Realtek(R) Audio)"
python -m winsharecast pair -d MacBook
python -m winsharecast --lang ja
```

## 注意

- Windows ファイアウォールで **プライベートネットワーク** を許可してください。
- 音声は既定でオフです。ステレオミキサーを有効にするか VB-Cable を入れ `--audio` を指定します。
- AirPlay はミラーリングではなく動画ストリーミングです。Mac / 新しい Apple TV は最初に `pair` を実行してください。
- 最低遅延には Miracast を使用してください。

## アーキテクチャ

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

## ビルド

`__version__` と一致する `vX.Y.Z` タグを push すると GitHub Actions が Windows 版をビルド・公開します。ローカル: `release.bat`。

## ライセンス

[GPL-3.0](LICENSE)。商用を含め、配布される改変版・派生物はすべて GPL-3.0 でオープンソース化する必要があります。同梱の ffmpeg も GPL です。
