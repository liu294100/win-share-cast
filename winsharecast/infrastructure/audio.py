"""Captures what the PC is playing (WASAPI loopback) and feeds raw PCM to ffmpeg's stdin.

Loopback delivers nothing while the PC is silent, so a pump thread writes at a steady clock
and pads with silence; otherwise ffmpeg would wait for audio and the video would stall.
"""
import array
import sys
import threading
import time


def apply_gain(pcm: bytes, gain: float) -> bytes:
    """Scale signed 16-bit PCM, clipping instead of wrapping."""
    if 0.999 <= gain <= 1.001:
        return pcm
    if gain <= 0.001:
        return bytes(len(pcm))
    samples = array.array("h")
    samples.frombytes(pcm[: len(pcm) - len(pcm) % 2])
    if sys.byteorder != "little":
        samples.byteswap()
    g = int(gain * 4096)
    for i, v in enumerate(samples):
        v = (v * g) >> 12
        samples[i] = 32767 if v > 32767 else (-32768 if v < -32768 else v)
    if sys.byteorder != "little":
        samples.byteswap()
    return samples.tobytes()


class LoopbackAudio:
    def __init__(self, module, pa, device: dict):
        self._m, self._pa, self._dev = module, pa, device
        self.rate = int(device["defaultSampleRate"])
        self.channels = max(1, int(device["maxInputChannels"]))
        self._stream = None
        self._stop = threading.Event()
        self._buf = bytearray()
        self._lock = threading.Lock()
        self.gain = 1.0

    @classmethod
    def open_default(cls) -> "LoopbackAudio | None":
        try:
            import pyaudiowpatch as pyaudio
        except ImportError:
            return None
        try:
            pa = pyaudio.PyAudio()
            wasapi = pa.get_host_api_info_by_type(pyaudio.paWASAPI)
            speakers = pa.get_device_info_by_index(wasapi["defaultOutputDevice"])
            device = speakers if speakers.get("isLoopbackDevice") else next(
                (lb for lb in pa.get_loopback_device_info_generator() if speakers["name"] in lb["name"]), None)
            if not device:
                pa.terminate()
                return None
            return cls(pyaudio, pa, device)
        except Exception:
            return None

    def ffmpeg_input(self) -> list[str]:
        return ["-f", "s16le", "-ar", str(self.rate), "-ac", str(self.channels),
                "-thread_queue_size", "4096", "-i", "pipe:0"]

    def start(self, sink) -> None:
        frame = self.channels * 2
        limit = self.rate * frame          # keep at most ~1s buffered

        def callback(data, frames, info, status):
            with self._lock:
                self._buf += data
                if len(self._buf) > limit:
                    del self._buf[:len(self._buf) - limit // 2]
            return None, self._m.paContinue

        self._stream = self._pa.open(format=self._m.paInt16, channels=self.channels, rate=self.rate, input=True,
                                     input_device_index=self._dev["index"], frames_per_buffer=960,
                                     stream_callback=callback)
        threading.Thread(target=self._pump, args=(sink,), daemon=True).start()

    def _pump(self, sink) -> None:
        frame = self.channels * 2
        start, sent = time.perf_counter(), 0
        while not self._stop.is_set():
            time.sleep(0.01)
            due = int((time.perf_counter() - start) * self.rate) * frame - sent
            if due <= 0:
                continue
            with self._lock:
                chunk = bytes(self._buf[:due])
                del self._buf[:len(chunk)]
            chunk = apply_gain(chunk, self.gain)
            if len(chunk) < due:
                chunk += b"\0" * (due - len(chunk))
            try:
                sink.write(chunk)
                sink.flush()
            except (OSError, ValueError):
                return
            sent += due

    def stop(self) -> None:
        self._stop.set()
        try:
            if self._stream:
                self._stream.stop_stream()
                self._stream.close()
        except Exception:
            pass
        try:
            self._pa.terminate()
        except Exception:
            pass
