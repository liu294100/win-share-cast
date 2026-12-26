"""A DLNA/UPnP MediaRenderer so phone apps (Bilibili, iQiyi, Tencent Video, BubbleUPnP, Kodi...)
can cast videos to this PC. Playback is done by mpv."""
import logging
import re
import socket
import struct
import threading
import uuid as uuidlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from xml.sax.saxutils import escape

from winsharecast.domain import Receiver, ReceiverKind
from winsharecast.domain.timefmt import fmt_time, parse_time
from winsharecast.infrastructure.network import local_ip, local_ips

from . import upnp_xml as ux
from .mpv_player import MpvPlayer

log = logging.getLogger(__name__)
SSDP_GROUP, SSDP_PORT = "239.255.255.250", 1900


def soap_action(header: str | None) -> str:
    return (header or "").strip('"').split("#")[-1]


def soap_args(body: bytes) -> dict[str, str]:
    text = body.decode("utf-8", "ignore")
    args = {}
    for m in re.finditer(r"<(?:\w+:)?(\w+)(?:\s[^>]*)?>([^<]*)</(?:\w+:)?\1>", text):
        args[m.group(1)] = m.group(2)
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


class DlnaRenderer(Receiver):
    kind = ReceiverKind.DLNA

    def __init__(self):
        self.uuid = str(uuidlib.uuid4())
        self.name = "WinShareCast"
        self.player = MpvPlayer()
        self.uri = self.meta = ""
        self.volume = 100
        self.muted = False
        self.state = "NO_MEDIA_PRESENT"
        self.loaded = ""
        self._running = False
        self._httpd = None
        self._sock = None
        self._stop = threading.Event()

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
        self.player.quit()
        self.state, self.uri, self.loaded = "NO_MEDIA_PRESENT", "", ""

    # ------------------------------------------------------------ ssdp
    def _target_list(self):
        u = f"uuid:{self.uuid}"
        mr = "urn:schemas-upnp-org:device:MediaRenderer:1"
        return [("upnp:rootdevice", f"{u}::upnp:rootdevice"), (u, u), (mr, f"{u}::{mr}"),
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

    def _location(self, peer_ip: str) -> str:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect((peer_ip, 9))
            ip = s.getsockname()[0]
        except OSError:
            ip = local_ip()
        finally:
            s.close()
        return f"http://{ip}:{self.port}/desc.xml"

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
            for target, usn in self._target_list():
                if st in ("ssdp:all", target):
                    resp = ("HTTP/1.1 200 OK\r\nCACHE-CONTROL: max-age=1800\r\nEXT:\r\n"
                            f"LOCATION: {self._location(addr[0])}\r\nSERVER: Windows/10 UPnP/1.0 WinShareCast/1.0\r\n"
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

    # ------------------------------------------------------------ actions
    def _transport_state(self) -> str:
        if not self.loaded:
            return "NO_MEDIA_PRESENT"
        if self.player.get("idle-active", True):
            return "STOPPED"
        return "PAUSED_PLAYBACK" if self.player.get("pause", False) else "PLAYING"

    def handle(self, service: str, action: str, a: dict) -> dict | None:
        """Returns response values, or None for an unknown action."""
        if service == "AVTransport":
            return self._av(action, a)
        if service == "RenderingControl":
            return self._rc(action, a)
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
                p.load(self.uri)
                p.command("set_property", "pause", False)
                self.loaded = self.uri
            return {}
        if action == "Play":
            if self.uri and self.loaded != self.uri:
                p.load(self.uri)
                self.loaded = self.uri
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
            if a.get("Unit") in ("REL_TIME", "ABS_TIME"):
                p.command("seek", parse_time(a.get("Target", "0")), "absolute")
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
                    "RelTime": pos, "AbsTime": pos, "RelCount": 0, "AbsCount": 0}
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
        types = {"AVTransport": ux.AV, "RenderingControl": ux.RC, "ConnectionManager": ux.CM}

        class H(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *args):
                pass

            def _send(self, code, body=b"", ctype="text/xml; charset=utf-8", extra=None):
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                for k, v in (extra or {}).items():
                    self.send_header(k, v)
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                path = self.path.split("?")[0]
                if path == "/desc.xml":
                    host = self.headers.get("Host", f"{local_ip()}:{outer.port}")
                    self._send(200, ux.device_description(outer.name, outer.uuid, f"http://{host}/").encode())
                    return
                m = re.fullmatch(r"/(\w+)/scpd\.xml", path)
                if m and m.group(1) in ux.SCPD:
                    self._send(200, ux.SCPD[m.group(1)].encode())
                    return
                self._send(404)

            def do_SUBSCRIBE(self):
                self._send(200, b"", extra={"SID": f"uuid:{uuidlib.uuid4()}", "TIMEOUT": "Second-1800"})

            def do_UNSUBSCRIBE(self):
                self._send(200)

            def do_POST(self):
                length = int(self.headers.get("Content-Length", 0) or 0)
                body = self.rfile.read(length) if length else b""
                m = re.fullmatch(r"/(\w+)/control", self.path.split("?")[0])
                if not m or m.group(1) not in types:
                    self._send(404)
                    return
                service = m.group(1)
                action = soap_action(self.headers.get("SOAPAction"))
                try:
                    values = outer.handle(service, action, soap_args(body))
                except Exception as e:          # never let a bad request kill the server
                    log.warning("action %s failed: %s", action, e)
                    values = None
                if values is None:
                    self._send(500, soap_fault())
                else:
                    self._send(200, soap_response(action, types[service], values))

        return H
