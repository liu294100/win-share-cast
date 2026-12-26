
"""A DLNA/UPnP MediaRenderer so phone apps can cast videos to this PC; mpv plays them.

Compatibility notes (what Chinese video apps such as Bilibili / Tencent Video / iQiyi / Youku and
generic DLNA controllers expect):
* a stable UDN across restarts (apps cache devices), a device icon and DLNA DMR-1.50 tag;
* GENA eventing: SUBSCRIBE must return a SID and the renderer must push LastChange NOTIFYs with
  TransportState / position, otherwise many apps think the cast failed and do nothing;
* CDN anti-hotlinking: send the app's Referer / User-Agent when fetching the video.

Apps whose casting is DRM-protected or uses a private protocol (Netflix, HBO Max, Disney+,
and YouTube's own Cast) cannot be received by any third-party DLNA/AirPlay receiver.
"""
import logging
import re
import socket
import struct
import threading
import time
import uuid as uuidlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from xml.sax.saxutils import escape

import requests

from winsharecast.domain import Receiver, ReceiverKind
from winsharecast.domain.timefmt import fmt_time, parse_time
from winsharecast.infrastructure.network import local_ip, local_ips
from winsharecast.infrastructure.paths import config_dir, resource_dir

from . import upnp_xml as ux
from .mpv_player import MpvPlayer
from .site_headers import headers_for

log = logging.getLogger(__name__)
SSDP_GROUP, SSDP_PORT = "239.255.255.250", 1900
MEDIA_RENDERER = "urn:schemas-upnp-org:device:MediaRenderer:1"
SERVICE_TYPES = {"AVTransport": ux.AV, "RenderingControl": ux.RC, "ConnectionManager": ux.CM}


def stable_uuid() -> str:
    f = config_dir() / "renderer_uuid.txt"
    try:
        value = f.read_text(encoding="utf-8").strip()
        uuidlib.UUID(value)
        return value
    except (OSError, ValueError):
        value = str(uuidlib.uuid4())
        f.write_text(value, encoding="utf-8")
        return value


def soap_action(header: str | None) -> str:
    return (header or "").strip('"').split("#")[-1]


def soap_args(body: bytes) -> dict[str, str]:
    text = body.decode("utf-8", "ignore")
    args = {}
    for m in re.finditer(r"<(?:\w+:)?(\w+)(?:\s[^>]*)?>([^<]*)</(?:\w+:)?\1>", text):
        args[m.group(1)] = (m.group(2).replace("&lt;", "<").replace("&gt;", ">")
                            .replace("&quot;", '"').replace("&apos;", "'").replace("&amp;", "&"))
    return args


def soap_response(action: str, stype: str, values: dict) -> bytes:
    inner = "".join(f"<{k}>{escape(str(v))}</{k}>" for k, v in values.items())
    return ('<?xml version="1.0" encoding="utf-8"?>'
            '<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" '
            's:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/"><s:Body>'
            f'<u:{action}Response xmlns:u="{stype}">{inner}</u:{action}Response></s:Body></s:Envelope>').encode()


def soap_fault(code: int = 401, text: str = "Invalid Action") -> bytes:
    return ('<?xml version="1.0"?><s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" '
            's:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/"><s:Body><s:Fault>'
            '<faultcode>s:Client</faultcode><faultstring>UPnPError</faultstring><detail>'
            f'<UPnPError xmlns="urn:schemas-upnp-org:control-1-0"><errorCode>{code}</errorCode>'
            f'<errorDescription>{text}</errorDescription></UPnPError></detail></s:Fault></s:Body></s:Envelope>').encode()


class _Subscription:
    def __init__(self, service: str, callbacks: list[str], timeout: int):
        self.sid = f"uuid:{uuidlib.uuid4()}"
        self.service, self.callbacks = service, callbacks
        self.expires = time.time() + timeout
        self.seq = 0


class DlnaRenderer(Receiver):
    kind = ReceiverKind.DLNA

    def __init__(self):
        self.uuid = stable_uuid()
        self.name = "WinShareCast"
        self.player = MpvPlayer()
        self.uri = self.meta = ""
        self.volume = 100
        self.muted = False
        self.loaded = ""
        self.port = 0
        self._running = False
        self._httpd = None
        self._sock = None
        self._stop = threading.Event()
        self._subs: dict[str, _Subscription] = {}
        self._subs_lock = threading.Lock()
        self._last_state = ""

    @property
    def running(self) -> bool:
        return self._running

    # ------------------------------------------------------------ lifecycle
    def start(self, name: str) -> None:
        self.name = name
        self.player.title = name
        self.player.ensure_started()
        self._stop.clear()
        self._httpd = ThreadingHTTPServer(("0.0.0.0", 0), self._handler())
        self._httpd.daemon_threads = True
        self.port = self._httpd.server_address[1]
        threading.Thread(target=self._httpd.serve_forever, daemon=True).start()
        self._start_ssdp()
        threading.Thread(target=self._event_loop, daemon=True).start()
        self._running = True

    def stop(self) -> None:
        if not self._running:
            return
        self._running = False
        self._stop.set()
        self._notify("byebye")
        if self._sock:
            self._sock.close()
        if self._httpd:
            self._httpd.shutdown()
            self._httpd.server_close()
        self.player.quit()
        self.uri = self.loaded = ""
        self._subs.clear()

    # ------------------------------------------------------------ ssdp
    def _target_list(self):
        u = f"uuid:{self.uuid}"
        return [("upnp:rootdevice", f"{u}::upnp:rootdevice"), (u, u), (MEDIA_RENDERER, f"{u}::{MEDIA_RENDERER}"),
                (ux.AV, f"{u}::{ux.AV}"), (ux.RC, f"{u}::{ux.RC}"), (ux.CM, f"{u}::{ux.CM}")]

    def _start_ssdp(self) -> None:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(("", SSDP_PORT))
        for ip in local_ips() or [local_ip()]:
            try:
                sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP,
                                struct.pack("4s4s", socket.inet_aton(SSDP_GROUP), socket.inet_aton(ip)))
            except OSError:
                pass
        sock.settimeout(1.0)
        self._sock = sock
        threading.Thread(target=self._ssdp_loop, daemon=True).start()
        threading.Thread(target=self._announce_loop, daemon=True).start()

    def _ip_for(self, peer_ip: str) -> str:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect((peer_ip, 9))
            return s.getsockname()[0]
        except OSError:
            return local_ip()
        finally:
            s.close()

    def _ssdp_loop(self) -> None:
        while not self._stop.is_set():
            try:
                data, addr = self._sock.recvfrom(4096)
            except socket.timeout:
                continue
            except OSError:
                return
            text = data.decode("utf-8", "ignore")
            if not text.upper().startswith("M-SEARCH"):
                continue
            st = re.search(r"^ST:\s*(.+)$", text, re.I | re.M)
            st = st.group(1).strip() if st else ""
            location = f"http://{self._ip_for(addr[0])}:{self.port}/desc.xml"
            for target, usn in self._target_list():
                if st in ("ssdp:all", target):
                    resp = ("HTTP/1.1 200 OK\r\nCACHE-CONTROL: max-age=1800\r\nEXT:\r\n"
                            f"LOCATION: {location}\r\nSERVER: Windows/10 UPnP/1.0 WinShareCast/1.0\r\n"
                            f"ST: {target}\r\nUSN: {usn}\r\n\r\n").encode()
                    try:
                        self._sock.sendto(resp, addr)
                    except OSError:
                        pass

    def _announce_loop(self) -> None:
        while not self._stop.is_set():
            self._notify("alive")
            self._stop.wait(30)

    def _notify(self, sub: str) -> None:
        for ip in local_ips():
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton(ip))
                s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
                for target, usn in self._target_list():
                    msg = ("NOTIFY * HTTP/1.1\r\n" f"HOST: {SSDP_GROUP}:{SSDP_PORT}\r\n"
                           "CACHE-CONTROL: max-age=1800\r\n"
                           f"LOCATION: http://{ip}:{self.port}/desc.xml\r\n"
                           f"NT: {target}\r\nNTS: ssdp:{sub}\r\nSERVER: Windows/10 UPnP/1.0 WinShareCast/1.0\r\n"
                           f"USN: {usn}\r\n\r\n").encode()
                    s.sendto(msg, (SSDP_GROUP, SSDP_PORT))
            except OSError:
                pass
            finally:
                s.close()

    # ------------------------------------------------------------ GENA eventing
    def subscribe(self, service: str, callback_header: str, timeout_header: str, sid: str | None) -> _Subscription | None:
        m = re.search(r"Second-(\d+)", timeout_header or "")
        timeout = max(60, min(int(m.group(1)) if m else 1800, 3600))
        with self._subs_lock:
            if sid:                                        # renewal
                sub = self._subs.get(sid)
                if sub:
                    sub.expires = time.time() + timeout
                return sub
            callbacks = re.findall(r"<([^>]+)>", callback_header or "")
            if not callbacks:
                return None
            sub = _Subscription(service, callbacks, timeout)
            self._subs[sub.sid] = sub
        threading.Thread(target=self._send_event, args=(sub, self._initial_event(service)), daemon=True).start()
        return sub

    def unsubscribe(self, sid: str) -> None:
        with self._subs_lock:
            self._subs.pop(sid, None)

    def _initial_event(self, service: str) -> str:
        if service == "RenderingControl":
            return ux.last_change(ux.RCS_EVENT_NS, {"Volume": self.volume, "Mute": int(self.muted)})
        if service == "AVTransport":
            return ux.last_change(ux.AVT_EVENT_NS, self._av_event_values())
        return ""

    def _av_event_values(self) -> dict:
        p = self.player
        return {"TransportState": self._transport_state(), "TransportStatus": "OK",
                "CurrentTrackURI": self.uri, "AVTransportURI": self.uri,
                "CurrentTrackDuration": fmt_time(p.get("duration", 0) or 0) if self.loaded else "00:00:00",
                "CurrentMediaDuration": fmt_time(p.get("duration", 0) or 0) if self.loaded else "00:00:00",
                "RelativeTimePosition": fmt_time(p.get("time-pos", 0) or 0) if self.loaded else "00:00:00",
                "CurrentTransportActions": "Play,Pause,Stop,Seek"}

    def _send_event(self, sub: _Subscription, event_xml: str) -> None:
        if not event_xml:
            return
        body = ux.propertyset(event_xml)
        headers = {"Content-Type": 'text/xml; charset="utf-8"', "NT": "upnp:event", "NTS": "upnp:propchange",
                   "SID": sub.sid, "SEQ": str(sub.seq)}
        sub.seq += 1
        for url in sub.callbacks:
            try:
                requests.request("NOTIFY", url, data=body, headers=headers, timeout=3)
                return
            except requests.RequestException:
                continue

    def publish(self, service: str = "AVTransport") -> None:
        event = self._initial_event(service)
        now = time.time()
        with self._subs_lock:
            for sid in [s for s, sub in self._subs.items() if sub.expires < now]:
                del self._subs[sid]
            targets = [s for s in self._subs.values() if s.service == service]
        for sub in targets:
            threading.Thread(target=self._send_event, args=(sub, event), daemon=True).start()

    def _event_loop(self) -> None:
        """Push AVTransport state changes, plus a position tick every 2s while playing."""
        tick = 0
        while not self._stop.wait(1.0):
            if not self._subs:
                continue
            state = self._transport_state()
            tick += 1
            if state != self._last_state or (state == "PLAYING" and tick % 2 == 0):
                self._last_state = state
                self.publish("AVTransport")

    # ------------------------------------------------------------ actions
    def _transport_state(self) -> str:
        if not self.loaded:
            return "NO_MEDIA_PRESENT" if not self.uri else "STOPPED"
        if not self.player.alive:
            return "STOPPED"
        if self.player.get("idle-active", True):
            # mpv is idle right after loadfile while it opens the network stream
            return "TRANSITIONING" if self.player.get("path") is None and self.loaded else "STOPPED"
        if self.player.get("pause", False):
            return "PAUSED_PLAYBACK"
        return "TRANSITIONING" if self.player.get("paused-for-cache", False) else "PLAYING"

    def _load(self, url: str, start: float = 0.0) -> None:
        ua, extra = headers_for(url)
        self.player.load(url, ua, extra, start)
        self.loaded = url

    def handle(self, service: str, action: str, a: dict) -> dict | None:
        """Returns response values, or None for an unknown action."""
        if service == "AVTransport":
            out = self._av(action, a)
            if out is not None and action in ("SetAVTransportURI", "Play", "Pause", "Stop", "Seek"):
                self.publish("AVTransport")
            return out
        if service == "RenderingControl":
            out = self._rc(action, a)
            if out is not None and action.startswith("Set"):
                self.publish("RenderingControl")
            return out
        if service == "ConnectionManager":
            return {"GetProtocolInfo": {"Source": "", "Sink": ux.SINK},
                    "GetCurrentConnectionIDs": {"ConnectionIDs": "0"},
                    "GetCurrentConnectionInfo": {"RcsID": 0, "AVTransportID": 0, "ProtocolInfo": "",
                                                 "PeerConnectionManager": "", "PeerConnectionID": -1,
                                                 "Direction": "Input", "Status": "OK"}}.get(action)
        return None

    def _av(self, action: str, a: dict):
        p = self.player
        if action == "SetAVTransportURI":
            self.uri, self.meta = a.get("CurrentURI", ""), a.get("CurrentURIMetaData", "")
            if self.uri:
                self._load(self.uri)       # most apps never send Play after SetAVTransportURI
            return {}
        if action == "Play":
            if self.uri and self.loaded != self.uri:
                self._load(self.uri)
            p.command("set_property", "pause", False)
            return {}
        if action == "Pause":
            p.command("set_property", "pause", True)
            return {}
        if action == "Stop":
            p.stop_playback()
            self.loaded = ""
            return {}
        if action == "Seek":
            unit, target = a.get("Unit", ""), a.get("Target", "0")
            if unit in ("REL_TIME", "ABS_TIME", "X_DLNA_REL_BYTE") or ":" in target:
                p.command("seek", parse_time(target), "absolute")
            return {}
        if action in ("Next", "Previous", "SetNextAVTransportURI"):
            return {}
        if action == "GetTransportInfo":
            return {"CurrentTransportState": self._transport_state(), "CurrentTransportStatus": "OK",
                    "CurrentSpeed": "1"}
        if action == "GetPositionInfo":
            pos = fmt_time(p.get("time-pos", 0) or 0)
            dur = fmt_time(p.get("duration", 0) or 0)
            return {"Track": 1, "TrackDuration": dur, "TrackMetaData": self.meta, "TrackURI": self.uri,
                    "RelTime": pos, "AbsTime": pos, "RelCount": 2147483647, "AbsCount": 2147483647}
        if action == "GetMediaInfo":
            return {"NrTracks": 1, "MediaDuration": fmt_time(p.get("duration", 0) or 0), "CurrentURI": self.uri,
                    "CurrentURIMetaData": self.meta, "NextURI": "", "NextURIMetaData": "",
                    "PlayMedium": "NETWORK", "RecordMedium": "NOT_IMPLEMENTED", "WriteStatus": "NOT_IMPLEMENTED"}
        if action == "GetDeviceCapabilities":
            return {"PlayMedia": "NETWORK", "RecMedia": "NOT_IMPLEMENTED", "RecQualityModes": "NOT_IMPLEMENTED"}
        if action == "GetTransportSettings":
            return {"PlayMode": "NORMAL", "RecQualityMode": "NOT_IMPLEMENTED"}
        if action == "GetCurrentTransportActions":
            return {"Actions": "Play,Pause,Stop,Seek"}
        return None

    def _rc(self, action: str, a: dict):
        if action == "GetVolume":
            return {"CurrentVolume": self.volume}
        if action == "SetVolume":
            self.volume = max(0, min(100, int(float(a.get("DesiredVolume", 100)))))
            self.player.command("set_property", "volume", self.volume)
            return {}
        if action == "GetMute":
            return {"CurrentMute": 1 if self.muted else 0}
        if action == "SetMute":
            self.muted = a.get("DesiredMute", "0") in ("1", "true", "True")
            self.player.command("set_property", "mute", self.muted)
            return {}
        if action == "ListPresets":
            return {"CurrentPresetNameList": "FactoryDefaults"}
        return None

    # ------------------------------------------------------------ http
    def _handler(self):
        outer = self
        icon_path = resource_dir() / "assets" / "logo.png"

        class H(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *args):
                pass

            def _send(self, code, body=b"", ctype="text/xml; charset=utf-8", extra=None):
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Server", "Windows/10 UPnP/1.0 WinShareCast/1.0")
                for k, v in (extra or {}).items():
                    self.send_header(k, v)
                self.end_headers()
                self.wfile.write(body)

            def _service(self, suffix):
                m = re.fullmatch(rf"/(\w+)/{suffix}", self.path.split("?")[0])
                return m.group(1) if m and m.group(1) in SERVICE_TYPES else None

            def do_GET(self):
                path = self.path.split("?")[0]
                if path == "/desc.xml":
                    host = self.headers.get("Host", f"{local_ip()}:{outer.port}")
                    self._send(200, ux.device_description(outer.name, outer.uuid, f"http://{host}/").encode())
                    return
                if path == "/icon.png" and icon_path.is_file():
                    self._send(200, icon_path.read_bytes(), "image/png")
                    return
                m = re.fullmatch(r"/(\w+)/scpd\.xml", path)
                if m and m.group(1) in ux.SCPD:
                    self._send(200, ux.SCPD[m.group(1)].encode())
                    return
                self._send(404)

            def do_SUBSCRIBE(self):
                service = self._service("event")
                if not service:
                    self._send(404)
                    return
                sub = outer.subscribe(service, self.headers.get("CALLBACK", ""), self.headers.get("TIMEOUT", ""),
                                      self.headers.get("SID"))
                if not sub:
                    self._send(412)
                    return
                timeout = max(1, int(sub.expires - time.time()))
                self._send(200, b"", extra={"SID": sub.sid, "TIMEOUT": f"Second-{timeout}"})

            def do_UNSUBSCRIBE(self):
                outer.unsubscribe(self.headers.get("SID", ""))
                self._send(200)

            def do_POST(self):
                length = int(self.headers.get("Content-Length", 0) or 0)
                body = self.rfile.read(length) if length else b""
                service = self._service("control")
                if not service:
                    self._send(404)
                    return
                action = soap_action(self.headers.get("SOAPAction"))
                try:
                    values = outer.handle(service, action, soap_args(body))
                except Exception as e:          # never let a bad request kill the server
                    log.warning("action %s failed: %s", action, e)
                    values = None
                if values is None:
                    self._send(500, soap_fault())
                else:
                    self._send(200, soap_response(action, SERVICE_TYPES[service], values))

        return H
