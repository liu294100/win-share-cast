"""Builds ffmpeg command lines for desktop capture."""
from winsharecast.domain.models import CastOptions


def capture_args(opts: CastOptions) -> list[str]:
    args = ["-f", "gdigrab", "-framerate", str(opts.fps), "-draw_mouse", "1", "-i", "desktop"]
    if opts.audio_device:
        args += ["-f", "dshow", "-i", f"audio={opts.audio_device}"]
    gop = str(opts.fps)
    args += ["-vf", f"scale=trunc(min(iw\\,{opts.max_width})/2)*2:-2",
             "-c:v", "libx264", "-preset", "ultrafast", "-tune", "zerolatency",
             "-pix_fmt", "yuv420p", "-profile:v", "main",
             "-b:v", opts.bitrate, "-maxrate", opts.bitrate, "-bufsize", "2M",
             "-g", gop, "-keyint_min", gop, "-sc_threshold", "0"]
    args += ["-c:a", "aac", "-b:a", "128k"] if opts.audio_device else ["-an"]
    return args


def mpegts_output() -> list[str]:
    return ["-f", "mpegts", "-muxdelay", "0", "pipe:1"]


def hls_output(playlist: str) -> list[str]:
    return ["-f", "hls", "-hls_time", "1", "-hls_list_size", "4",
            "-hls_flags", "delete_segments+omit_endlist", playlist]
