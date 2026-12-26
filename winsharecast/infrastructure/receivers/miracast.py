"""Android "Cast / Smart View / Screen Mirroring" (Miracast) to this PC.

Windows ships the receiver itself: the "Wireless Display" app (Microsoft.PPIProjection, an optional
feature on Windows 10/11). While it is open, Android phones see this PC under Cast / Smart View /
Screen mirroring / 无线投屏 and can mirror screen + sound. Third-party code cannot implement Miracast
(it needs Wi-Fi Direct in the Wi-Fi driver), so we drive the Windows app.
"""
import subprocess
import time

from winsharecast.domain import Receiver, ReceiverKind
from winsharecast.domain.errors import ReceiverFailed
from winsharecast.infrastructure.paths import NO_WINDOW

APP_ID = r"shell:AppsFolder\Microsoft.PPIProjection_cw5n1h2txyewy!Microsoft.PPIProjection"
# the app's process: C:\Windows\SystemApps\Microsoft.PPIProjection_cw5n1h2txyewy\Receiver.exe
FIND_PROC = ("Get-Process -Name Receiver -ErrorAction SilentlyContinue | "
             "Where-Object { $_.Path -like '*PPIProjection*' }")


def _ps(cmd: str, timeout: float = 15) -> str:
    try:
        return subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True,
                              timeout=timeout, creationflags=NO_WINDOW).stdout.strip()
    except Exception:
        return ""


def app_installed() -> bool:
    return bool(_ps("(Get-AppxPackage -Name Microsoft.PPIProjection).PackageFamilyName"))


def wifi_supports_display() -> bool | None:
    try:
        out = subprocess.run(["netsh", "wlan", "show", "drivers"], capture_output=True, timeout=8,
                             creationflags=NO_WINDOW).stdout.decode("utf-8", "ignore")
    except Exception:
        return None
    for line in out.splitlines():
        if "Wireless Display" in line or "无线显示" in line:
            return "Yes" in line.split(":", 1)[-1] or "是" in line.split(":", 1)[-1]
    return None


def app_running() -> bool:
    out = _ps(FIND_PROC + " | Select-Object -First 1 -Expand Id")
    return out.isdigit()


class MiracastReceiver(Receiver):
    kind = ReceiverKind.MIRACAST
    one_shot = False

    def __init__(self):
        self._started = False

    @property
    def running(self) -> bool:
        return self._started and app_running()

    def start(self, name: str) -> None:
        if not app_installed():
            # opens Settings > Optional features so the user can add "Wireless Display"
            subprocess.Popen(["explorer.exe", "ms-settings:optionalfeatures"])
            raise ReceiverFailed("wireless_display_missing")
        if wifi_supports_display() is False:
            raise ReceiverFailed("wifi_no_miracast")
        subprocess.Popen(["explorer.exe", APP_ID])
        end = time.time() + 8
        while time.time() < end and not app_running():
            time.sleep(0.5)
        self._started = True

    def stop(self) -> None:
        if self._started:
            _ps(FIND_PROC + " | Stop-Process -Force")
        self._started = False

    @staticmethod
    def open_settings() -> None:
        subprocess.Popen(["explorer.exe", "ms-settings:project"])
