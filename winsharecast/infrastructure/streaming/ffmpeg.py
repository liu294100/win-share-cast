"""Builds ffmpeg command lines for desktop capture."""
from winsharecast.domain.models import CastOptions


def capture_args(opts: CastOptions, audio_input: list[str] | None = None) -> list[str]:
    args = ["-f", "gdigrab", "-thread_queue_size", "1024", "-framerate", str(opts.fps), "-draw_mouse", "1"]
    if opts.region:
        x, y, w, h = opts.region
        args += ["-offset_x", str(x), "-offset_y", str(y), "-video_size", f"{w - w % 2}x{h - h % 2}"]
    args += ["-i", "desktop"]
    if audio_input:
        args += audio_input
    elif opts.audio_device:
        args += ["-f", "dshow", "-i", f"audio={opts.audio_device}"]
    has_audio = bool(audio_input or opts.audio_device)
    if has_audio:
        args += ["-map", "0:v:0", "-map", "1:a:0"]
    gop = str(opts.fps)
    args += ["-vf", f"scale=trunc(min(iw\\,{opts.max_width})/2)*2:-2",
             "-c:v", "libx264", "-preset", "ultrafast", "-tune", "zerolatency",
             "-pix_fmt", "yuv420p", "-profile:v", "main",
             "-b:v", opts.bitrate, "-maxrate", opts.bitrate, "-bufsize", "2M",
             "-g", gop, "-keyint_min", gop, "-sc_threshold", "0"]
    args += (["-c:a", "aac", "-b:a", "160k", "-ac", "2", "-ar", "48000", "-af", "aresample=async=1000"]
             if has_audio else ["-an"])
    return args


def mpegts_output() -> list[str]:
    return ["-f", "mpegts", "-muxdelay", "0", "pipe:1"]


def hls_output(playlist: str) -> list[str]:
    return ["-f", "hls", "-hls_time", "1", "-hls_list_size", "4",
            "-hls_flags", "delete_segments+omit_endlist", playlist]
