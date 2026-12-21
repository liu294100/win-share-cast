<p align="center"><img src="../assets/logo.png" width="96" alt="WinShareCast"></p>

<h1 align="center">WinShareCast</h1>

<p align="center">Windows 无线投屏工具：投到智能电视、Apple TV、Mac 和 Chromecast。</p>

<p align="center"><a href="../README.md">English</a> | <b>简体中文</b> | <a href="README.ja.md">日本語</a> | <a href="README.ko.md">한국어</a> | <a href="README.fr.md">Français</a> | <a href="README.de.md">Deutsch</a> | <a href="README.es.md">Español</a> | <a href="README.pt.md">Português</a> | <a href="README.it.md">Italiano</a> | <a href="README.ru.md">Русский</a> | <a href="README.ms.md">Bahasa Melayu</a> | <a href="README.th.md">ไทย</a></p>

<p align="center">
  <img alt="Windows" src="https://img.shields.io/badge/platform-Windows%2010%2F11-0078D6">
  <img alt="Python" src="https://img.shields.io/badge/python-3.10%2B-3776AB">
  <img alt="License" src="https://img.shields.io/badge/license-GPL--3.0-blue">
</p>

## 功能

- 自动发现局域网接收设备（SSDP + mDNS）
- 一个应用支持 DLNA / AirPlay / Google Cast / Miracast
- 现代深色界面，支持 12 种语言
- 单文件便携 `.exe`，内置 ffmpeg

## 支持的协议

| 协议 | 接收端 | 延迟 |
|---|---|---|
| DLNA / UPnP | 绝大多数智能电视 | 1–3 s |
| AirPlay | Apple TV、macOS 12+ 隔空播放接收器 | 2–5 s |
| Google Cast | Chromecast、Android TV | 2–5 s |
| Miracast | 支持屏幕镜像的电视（调用 Windows 投影面板） | < 0.5 s |

## 下载

在 [Releases](https://github.com/liu294100/win-share-cast/releases) 下载 `WinShareCast-x.y.z-windows-x64.zip`，解压后运行 `WinShareCast.exe`。

## 源码运行

```bat
git clone <repo-url> win-share-cast
cd win-share-cast
pip install -r requirements.txt
winget install Gyan.FFmpeg
python -m winsharecast
```

## 命令行

```bat
python -m winsharecast scan
python -m winsharecast cast -d "Living Room" --quality hd --fps 30
python -m winsharecast cast -p dlna
python -m winsharecast cast --audio "Stereo Mix (Realtek(R) Audio)"
python -m winsharecast pair -d MacBook
python -m winsharecast --lang zh-CN
```

## 注意事项

- Windows 防火墙弹窗时请允许 **专用网络** 访问。
- 默认不传声音；启用“立体声混音”或安装 VB-Cable 后用 `--audio` 指定。
- AirPlay 为视频推流而非真正镜像；Mac / 新款 Apple TV 需先执行一次 `pair`。
- 追求最低延迟请使用 Miracast。

## 架构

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

## 构建

推送与 `__version__` 一致的 `vX.Y.Z` 标签，GitHub Actions 会自动构建并发布 Windows 版本。本地构建：`release.bat`。

## 许可证

[GPL-3.0](../LICENSE)。任何分发的修改版或衍生作品（包括商业用途）都必须以 GPL-3.0 开源。内置的 ffmpeg 同为 GPL 授权。
