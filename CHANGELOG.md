# Changelog

## v1.2.2

- iPhone mirroring: detect when the Apple Bonjour service is stopped or crashed (UxPlay dnssd error -65563, iPhones can't find the PC). The app now offers to restart it with one admin prompt and configures Windows to auto-restart Bonjour after a crash
- The UxPlay watchdog no longer loops forever on a broken Bonjour; it stops and shows the reason

## v1.2.1

- Fix screen casting in the release build: the bundled nightly ffmpeg rejected `-thread_queue_size` on gdigrab, so no stream was produced. The option is removed and the build now pins the stable FFmpeg 9.1 branch
- Fix stream URLs pointing at TUN adapters (Mihomo 198.18.x, Tailscale 100.x): the LAN address on the receiver's subnet is used now, for screen, video and the DLNA receiver

## v1.2.0

- Screen casting: choose a display or all displays merged; PC sound is sent by default (WASAPI loopback) with a live volume slider (0–150%)
- Video casting: seeking works everywhere, including the TV's own remote (seekable VOD HLS for transcoded files, DLNA time-seek, restart fallback); ⏪ / ⏩ buttons
- Fix: screen casting to DLNA TVs crashed the stream server as soon as the TV connected
- Receive: iPhone mirroring no longer freezes (UxPlay output pipe), opens in a window (Alt+Enter = full screen), auto-restarts if UxPlay crashes
- Receive: app video casting (Bilibili, Tencent Video, iQiyi, Youku…) now reports playback state (UPnP eventing), stable device ID, CDN Referer handling
- Receive: Android wireless mirroring via Windows Wireless Display (Miracast); scrcpy gains Wi-Fi discovery, pairing and USB → Wi-Fi
- Settings: optional proxy for internet video, optional "PC downloads YouTube video" AirPlay mode (off by default: UxPlay 1.73.7 can crash when leaving a YouTube video)
- Note: YouTube / Netflix / Disney+ / HBO Max cast buttons only target Chromecast or certified devices and never list a PC

## v1.1.0

- Cast videos, web links and m3u8 streams to TVs, Apple TV and Chromecast with automatic format fallback (direct → MPEG-TS → re-encode → MPEG-PS); pause, seek and volume control
- Wider DLNA TV compatibility: reads each TV's supported formats, RenderingControl volume, transport state checks
- New Receive page: iPhone/iPad mirroring (UxPlay), DLNA renderer for phone apps (mpv), Android mirroring over USB/Wi-Fi (scrcpy), Windows wireless display shortcut
- CLI: `play` and `receive` commands
- Release bundles ffmpeg/ffprobe, mpv, scrcpy and UxPlay (see THIRD_PARTY.md)

## v1.0.0

- First release: DLNA, AirPlay, Google Cast and Miracast casting
- Modern dark GUI with 12 languages
- Windows x64 build via GitHub Actions (ffmpeg bundled)
