"""DLNA / UPnP AVTransport control (Xiaomi, Hisense, TCL, Sony, Samsung, LG, TV boxes...)."""
import time
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

import requests

from winsharecast.domain import Caster, MediaPlan, PlaybackStatus, Protocol
from winsharecast.domain.errors import DeviceUnavailable
from winsharecast.domain.models import StreamFormat
from winsharecast.domain.timefmt import fmt_time, parse_time

FLAGS_STREAM = "01700000000000000000000000000000"
PN_BY_MIME = {"video/mp2t": "MPEG_TS_HD_NA", "video/mpeg": "MPEG_PS_PAL", "audio/mpeg": "MP3"}


OP_BY_SEEK_MODE = {"byte": "01", "time": "10", "native": "01", "none": "00"}


def build_didl(url: str, mime: str, title: str, seekable: bool = True, duration: float | None = None,
               size: int | None = None, seek_mode: str | None = None) -> str:
    audio = mime.startswith("audio/")
    klass = "object.item.audioItem.musicTrack" if audio else "object.item.videoItem"
    op = OP_BY_SEEK_MODE.get(seek_mode or ("byte" if seekable else "none"), "00")
    fields = [f"DLNA.ORG_PN={PN_BY_MIME[mime]}"] if mime in PN_BY_MIME else []
    fields += [f"DLNA.ORG_OP={op}", f"DLNA.ORG_CI={'1' if seek_mode == 'time' else '0'}",
               f"DLNA.ORG_FLAGS={FLAGS_STREAM}"]
    attrs = ""
    if duration:
        attrs += f' duration="{fmt_time(duration)}.000"'
    if size:
        attrs += f' size="{int(size)}"'
    return ('<DIDL-Lite xmlns="urn:schemas-upnp-org:metadata-1-0/DIDL-Lite/" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/" '
            'xmlns:upnp="urn:schemas-upnp-org:metadata-1-0/upnp/">'
            f'<item id="0" parentID="-1" restricted="1"><dc:title>{escape(title)}</dc:title>'
            f'<upnp:class>{klass}</upnp:class>'
            f'<res protocolInfo="http-get:*:{mime}:{";".join(fields)}"{attrs}>{escape(url)}</res>'
            '</item></DIDL-Lite>')


def parse_sink(sink: str) -> set[str] | None:
    mimes = set()
    for item in sink.split(","):
        parts = item.strip().split(":")
        if len(parts) >= 3 and parts[0].lower() == "http-get" and "/" in parts[2]:
            mimes.add(parts[2].lower())
    return mimes or None


def parse_soap(body: bytes) -> dict[str, str]:
    out: dict[str, str] = {}
    try:
        root = ET.fromstring(body)
    except ET.ParseError:
        return out
    for el in root.iter():
        tag = el.tag.rsplit("}", 1)[-1]
        if el.text and tag not in ("Envelope", "Body"):
            out[tag] = el.text
    return out


class DlnaCaster(Caster):
    protocol = Protocol.DLNA
    stream_format = StreamFormat.MPEGTS
    supports_media = True

    def __init__(self, device):
        super().__init__(device)
        self._mimes: set[str] | None = None
        self._mimes_loaded = False

    # ------------------------------------------------------------ soap
    def _call(self, kind: str, action: str, body: str = "") -> dict[str, str]:
        ex = self.device.extra
        url = ex.get(f"{kind}_url") or (ex["control_url"] if kind == "av" else None)
        stype = ex.get(f"{kind}_type") or (ex["service_type"] if kind == "av" else None)
        if not url:
            raise DeviceUnavailable(f"no {kind} service")
        env = ('<?xml version="1.0" encoding="utf-8"?>'
               '<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" '
               's:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/"><s:Body>'
               f'<u:{action} xmlns:u="{stype}">{body}</u:{action}></s:Body></s:Envelope>')
        try:
            r = requests.post(url, data=env.encode(), timeout=6, headers={
                "Content-Type": 'text/xml; charset="utf-8"', "SOAPAction": f'"{stype}#{action}"'})
        except requests.RequestException as e:
            raise DeviceUnavailable(str(e)) from e
        if r.status_code >= 400:
            raise DeviceUnavailable(f"{action}: HTTP {r.status_code}")
        return parse_soap(r.content)

    def _av(self, action: str, body: str = "") -> dict[str, str]:
        return self._call("av", action, "<InstanceID>0</InstanceID>" + body)

    # ------------------------------------------------------------ mirroring
    def play(self, url):
        self.stop()
        self.play_media(MediaPlan(url, "video/mp2t", "ts", seekable=False, live=True), "WinShareCast")

    def stop(self):
        try:
            self._av("Stop")
        except Exception:
            pass

    # ------------------------------------------------------------ media
    def accepted_mimes(self):
        if not self._mimes_loaded:
            self._mimes_loaded = True
            try:
                self._mimes = parse_sink(self._call("cm", "GetProtocolInfo").get("Sink", ""))
            except Exception:
                self._mimes = None
        return self._mimes

    def play_media(self, plan, title):
        try:
            self._av("Stop")
        except Exception:
            pass
        meta = escape(build_didl(plan.url, plan.mime, title, plan.seekable, plan.duration, plan.size,
                                 plan.seek_mode))
        self._av("SetAVTransportURI", f"<CurrentURI>{escape(plan.url)}</CurrentURI>"
                                      f"<CurrentURIMetaData>{meta}</CurrentURIMetaData>")
        self._av("Play", "<Speed>1</Speed>")

    def wait_playing(self, timeout):
        end, started = time.time() + timeout, time.time()
        while time.time() < end:
            try:
                state = self._av("GetTransportInfo").get("CurrentTransportState", "")
            except Exception:
                return True
            if state == "PLAYING":
                return True
            if state in ("STOPPED", "NO_MEDIA_PRESENT") and time.time() - started > 4:
                return False
            time.sleep(0.6)
        return False

    def pause(self):
        self._av("Pause")

    def resume(self):
        self._av("Play", "<Speed>1</Speed>")

    def seek(self, seconds):
        last = None
        for unit in ("REL_TIME", "ABS_TIME"):       # some TVs only accept one of the two
            try:
                self._av("Seek", f"<Unit>{unit}</Unit><Target>{fmt_time(seconds)}</Target>")
                return
            except DeviceUnavailable as e:
                last = e
        raise last

    def set_volume(self, percent):
        self._call("rc", "SetVolume", f"<InstanceID>0</InstanceID><Channel>Master</Channel>"
                                       f"<DesiredVolume>{int(percent)}</DesiredVolume>")

    def status(self):
        pos = self._av("GetPositionInfo")
        state = self._av("GetTransportInfo").get("CurrentTransportState", "")
        return PlaybackStatus(parse_time(pos.get("RelTime", "0")), parse_time(pos.get("TrackDuration", "0")),
                              state == "PLAYING", state)
