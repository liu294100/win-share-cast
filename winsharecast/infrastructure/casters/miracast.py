"""Miracast: opens the built-in Windows "Cast" flyout (Win+K)."""
import ctypes
import subprocess
import time

from winsharecast.domain import Caster, Protocol
from winsharecast.domain.models import StreamFormat

VK_LWIN, VK_K, KEYEVENTF_KEYUP = 0x5B, 0x4B, 0x0002


class MiracastCaster(Caster):
    protocol = Protocol.MIRACAST
    stream_format = StreamFormat.NONE

    def play(self, url=None):
        try:
            user32 = ctypes.windll.user32
            user32.keybd_event(VK_LWIN, 0, 0, 0)
            user32.keybd_event(VK_K, 0, 0, 0)
            time.sleep(0.05)
            user32.keybd_event(VK_K, 0, KEYEVENTF_KEYUP, 0)
            user32.keybd_event(VK_LWIN, 0, KEYEVENTF_KEYUP, 0)
        except Exception:
            subprocess.Popen(["explorer.exe", "ms-settings-connectabledevices:devicediscovery"])

    def stop(self):
        pass
