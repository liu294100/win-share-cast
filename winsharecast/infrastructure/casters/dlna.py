"""DLNA / UPnP AVTransport control."""
from xml.sax.saxutils import escape

import requests

from winsharecast.domain import Caster, Protocol
from winsharecast.domain.errors import DeviceUnavailable
from winsharecast.domain.models import StreamFormat
from winsharecast.infrastructure.streaming.http_server import DLNA_FEATURES

DIDL = ('<DIDL-Lite xmlns="urn:schemas-upnp-org:metadata-1-0/DIDL-Lite/" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" '
        'xmlns:upnp="urn:schemas-upnp-org:metadata-1-0/upnp/">'
        '<item id="0" parentID="-1" restricted="1"><dc:title>WinShareCast</dc:title>'
        '<upnp:class>object.item.videoItem</upnp:class>'
        f'<res protocolInfo="http-get:*:video/mp2t:{DLNA_FEATURES}">{{url}}</res></item></DIDL-Lite>')


class DlnaCaster(Caster):
    protocol = Protocol.DLNA
    stream_format = StreamFormat.MPEGTS

    def _soap(self, action: str, body: str = "") -> None:
        stype = self.device.extra["service_type"]
        env = ('<?xml version="1.0" encoding="utf-8"?>'
               '<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" '
               's:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/"><s:Body>'
               f'<u:{action} xmlns:u="{stype}"><InstanceID>0</InstanceID>{body}</u:{action}>'
               '</s:Body></s:Envelope>')
        try:
            r = requests.post(self.device.extra["control_url"], data=env.encode(), timeout=5, headers={
                "Content-Type": 'text/xml; charset="utf-8"', "SOAPAction": f'"{stype}#{action}"'})
        except requests.RequestException as e:
            raise DeviceUnavailable(str(e)) from e
        if r.status_code >= 400:
            raise DeviceUnavailable(f"{action}: HTTP {r.status_code}")

    def play(self, url):
        self.stop()
        meta = escape(DIDL.format(url=escape(url)))
        self._soap("SetAVTransportURI",
                   f"<CurrentURI>{escape(url)}</CurrentURI><CurrentURIMetaData>{meta}</CurrentURIMetaData>")
        self._soap("Play", "<Speed>1</Speed>")

    def stop(self):
        try:
            self._soap("Stop")
        except Exception:
            pass
