"""Enumerates physical monitors (Windows)."""
import ctypes
import os
from ctypes import wintypes
from dataclasses import replace

from winsharecast.domain import Monitor

MONITORINFOF_PRIMARY = 1


class _MONITORINFOEXW(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
                ("dwFlags", wintypes.DWORD), ("szDevice", wintypes.WCHAR * 32)]


def make_dpi_aware() -> None:
    """Monitor coordinates must be physical pixels, the same space ffmpeg's gdigrab uses."""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def list_monitors() -> list[Monitor]:
    if os.name != "nt":
        return []
    make_dpi_aware()
    found: list[Monitor] = []
    proto = ctypes.WINFUNCTYPE(ctypes.c_int, wintypes.HMONITOR, wintypes.HDC,
                               ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)

    def callback(hmon, _hdc, _rect, _lp):
        info = _MONITORINFOEXW()
        info.cbSize = ctypes.sizeof(info)
        if ctypes.windll.user32.GetMonitorInfoW(hmon, ctypes.byref(info)):
            r = info.rcMonitor
            found.append(Monitor(0, info.szDevice, r.left, r.top, r.right - r.left, r.bottom - r.top,
                                 bool(info.dwFlags & MONITORINFOF_PRIMARY)))
        return 1

    ctypes.windll.user32.EnumDisplayMonitors(None, None, proto(callback), 0)
    found.sort(key=lambda m: (not m.primary, m.x, m.y))
    return [replace(m, index=i) for i, m in enumerate(found)]


def resolve_region(index: int) -> tuple[int, int, int, int] | None:
    """None means the whole virtual desktop (all monitors merged)."""
    if index < 0:
        return None
    monitors = list_monitors()
    if not monitors:
        return None
    return monitors[min(index, len(monitors) - 1)].region
