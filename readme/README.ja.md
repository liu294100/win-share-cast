<p align="center"><img src="../assets/logo.png" width="96" alt="WinShareCast"></p>

<h1 align="center">WinShareCast</h1>

<p align="center">Windows 向けワイヤレス画面キャスト — スマートテレビ、Apple TV、Mac、Chromecast へ。</p>

<p align="center"><a href="../README.md">English</a> | <a href="README.zh-CN.md">简体中文</a> | <b>日本語</b> | <a href="README.ko.md">한국어</a> | <a href="README.fr.md">Français</a> | <a href="README.de.md">Deutsch</a> | <a href="README.es.md">Español</a> | <a href="README.pt.md">Português</a> | <a href="README.it.md">Italiano</a> | <a href="README.ru.md">Русский</a> | <a href="README.ms.md">Bahasa Melayu</a> | <a href="README.th.md">ไทย</a></p>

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

## 動画・リンク・m3u8 のキャスト

ローカル動画（mp4/mkv/avi など）、Web リンク、m3u8 ストリームをキャストできます。デバイスごとに最適な形式を選び、必要なときだけ変換します。PC から一時停止・シーク・音量調整が可能です。

## 受信（スマホ → PC）

| 送信元 | 方法 | エンジン |
|---|---|---|
| iPhone / iPad 画面ミラーリング | コントロールセンター → 画面ミラーリング | UxPlay |
| Android・iOS アプリ（Bilibili、iQiyi、YouTube など） | アプリのキャストアイコン（DLNA） | DLNA renderer + mpv |
| Android 画面ミラーリング | USB またはワイヤレスデバッグ | scrcpy |
| Android ワイヤレスディスプレイ | Windows「この PC へのプロジェクション」 | Miracast |

> iPhone ミラーリングには Apple Bonjour が必要です（iTunes または「Bonjour Print Services for Windows」に同梱）。Google Cast の受信は不可能です（受信側プロトコルが非公開のため）。

## ダウンロード

[Releases](https://github.com/liu294100/win-share-cast/releases) から `WinShareCast-x.y.z-windows-x64.zip` を取得し、解凍して `WinShareCast.exe` を実行します。

## ソースから実行

```bat
git clone <repo-url> win-share-cast
cd win-share-cast
run.bat
```

## コマンドライン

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

## ビルド

`__version__` と一致する `vX.Y.Z` タグを push すると GitHub Actions が Windows 版をビルド・公開します。ローカル: `release.bat`。

## ライセンス

[GPL-3.0](../LICENSE)。商用を含め、配布される改変版・派生物はすべて GPL-3.0 でオープンソース化する必要があります。同梱の ffmpeg も GPL です。
