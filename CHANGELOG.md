# Changelog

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
