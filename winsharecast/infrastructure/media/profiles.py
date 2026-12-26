"""ffmpeg argument builders for every output profile."""
import os

from winsharecast.domain import MediaInfo, MediaSource

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) WinShareCast/1.0"
AUDIO = ["-c:a", "aac", "-b:a", "192k", "-ac", "2"]


def input_args(source: MediaSource) -> list[str]:
    if not source.is_remote:
        return []
    args = ["-user_agent", UA]
    if source.uri.lower().startswith(("http://", "https://")):
        args += ["-reconnect", "1", "-reconnect_streamed", "1", "-reconnect_delay_max", "5"]
    return args


def can_copy_video(info: MediaInfo) -> bool:
    return info.vcodec == "h264" and info.pix_fmt in ("", "yuv420p", "yuvj420p")


def is_audio_only(info: MediaInfo) -> bool:
    return info.acodec is not None and info.vcodec in (None, "mjpeg", "png", "bmp")


def _video(info: MediaInfo, force_transcode: bool) -> list[str]:
    if not force_transcode and can_copy_video(info):
        return ["-c:v", "copy"]
    return ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-maxrate", "8M", "-bufsize", "16M",
            "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.1",
            "-vf", "scale='min(1920,iw)':-2"]


def _codecs(info: MediaInfo, force_transcode: bool = False) -> list[str]:
    if is_audio_only(info):
        return ["-map", "0:a:0", "-vn"] + AUDIO
    return ["-map", "0:v:0?", "-map", "0:a:0?"] + _video(info, force_transcode) + AUDIO


def ts_args(info: MediaInfo, force_transcode: bool = False) -> list[str]:
    """MPEG-TS, understood by almost every TV (video copied when it is already H.264)."""
    return _codecs(info, force_transcode) + ["-f", "mpegts", "-muxdelay", "0"]


def ps_args(info: MediaInfo) -> list[str]:
    """MPEG-2 program stream, the oldest and most compatible format."""
    return ["-map", "0:v:0?", "-map", "0:a:0?",
            "-c:v", "mpeg2video", "-b:v", "6M", "-maxrate", "8M", "-bufsize", "2M",
            "-vf", "scale='min(1280,iw)':-2", "-pix_fmt", "yuv420p",
            "-c:a", "mp2", "-b:a", "192k", "-ac", "2", "-f", "mpeg"]


def fmp4_args(info: MediaInfo) -> list[str]:
    """Fragmented MP4 stream (Chromecast)."""
    return _codecs(info) + ["-movflags", "frag_keyframe+empty_moov+default_base_moof", "-f", "mp4"]


def hls_args(info: MediaInfo, outdir: str) -> list[str]:
    """HLS playlist written to `outdir` (AirPlay)."""
    return _codecs(info) + ["-f", "hls", "-hls_time", "4", "-hls_list_size", "0",
                            "-hls_playlist_type", "event", "-hls_flags", "independent_segments",
                            "-hls_segment_filename", os.path.join(outdir, "seg%05d.ts"),
                            os.path.join(outdir, "index.m3u8")]
