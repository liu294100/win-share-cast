# Third-party software

WinShareCast is released under the GPL-3.0 (see `LICENSE`). The Windows release archive also ships the following
unmodified programs in the `tools/` folder. Each keeps its own license; their source code is available from the links.

| Program | Used for | License | Source |
|---|---|---|---|
| FFmpeg | screen capture, transcoding | GPL-3.0 (BtbN GPL build) | https://github.com/FFmpeg/FFmpeg |
| mpv | plays videos cast from phones | GPL-2.0+ | https://github.com/mpv-player/mpv |
| scrcpy | Android screen mirroring | Apache-2.0 | https://github.com/Genymobile/scrcpy |
| UxPlay | iPhone / iPad AirPlay mirroring | GPL-3.0 | https://github.com/FDH2/UxPlay |
| GStreamer (inside UxPlay build) | media pipeline | LGPL-2.1+ | https://gstreamer.freedesktop.org |

Python libraries: customtkinter (MIT), requests (Apache-2.0), zeroconf (LGPL-2.1), pyatv (MIT), PyChromecast (MIT).

iPhone mirroring needs Apple's Bonjour service (installed with iTunes or "Bonjour Print Services for Windows");
it is not bundled.
