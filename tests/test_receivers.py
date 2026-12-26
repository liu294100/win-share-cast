import json
import threading
import unittest
import urllib.request

from winsharecast.infrastructure.receivers import upnp_xml as ux
from winsharecast.infrastructure.receivers.android import parse_devices
from winsharecast.infrastructure.receivers.dlna_renderer import (DlnaRenderer, soap_action, soap_args,
                                                                soap_fault, soap_response)
from winsharecast.infrastructure.discovery.ssdp import SsdpDiscoverer
import xml.etree.ElementTree as ET


class FakePlayer:
    alive = True

    def __init__(self):
        self.loaded, self.props = [], {"idle-active": False, "pause": False, "time-pos": 65, "duration": 600, "path": "x"}
        self.cmds = []

    def load(self, url, ua=None, headers=None, start=0.0): self.loaded.append(url)
    def get(self, prop, default=None): return self.props.get(prop, default)
    def command(self, *c): self.cmds.append(c); return None
    def stop_playback(self): self.props["idle-active"] = True
    def ensure_started(self): pass
    def quit(self): pass


class RendererTest(unittest.TestCase):
    def setUp(self):
        self.r = DlnaRenderer()
        self.r.player = FakePlayer()

    def test_soap_helpers(self):
        body = (b'<s:Envelope xmlns:s="x"><s:Body><u:SetAVTransportURI xmlns:u="y"><InstanceID>0</InstanceID>'
                b'<CurrentURI>http://a/b.mp4</CurrentURI><CurrentURIMetaData></CurrentURIMetaData>'
                b'</u:SetAVTransportURI></s:Body></s:Envelope>')
        args = soap_args(body)
        self.assertEqual(args["CurrentURI"], "http://a/b.mp4")
        self.assertEqual(soap_action('"urn:schemas-upnp-org:service:AVTransport:1#Play"'), "Play")
        ET.fromstring(soap_response("Play", ux.AV, {"A": "x<y"}))
        ET.fromstring(soap_fault())

    def test_set_uri_and_play(self):
        self.r.handle("AVTransport", "SetAVTransportURI", {"CurrentURI": "http://a/b.mp4", "CurrentURIMetaData": ""})
        self.assertEqual(self.r.player.loaded, ["http://a/b.mp4"])
        self.assertEqual(self.r.handle("AVTransport", "GetTransportInfo", {})["CurrentTransportState"], "PLAYING")
        pos = self.r.handle("AVTransport", "GetPositionInfo", {})
        self.assertEqual((pos["RelTime"], pos["TrackDuration"]), ("0:01:05", "0:10:00"))

    def test_pause_seek_volume_stop(self):
        self.r.handle("AVTransport", "SetAVTransportURI", {"CurrentURI": "http://a/b.mp4"})
        self.r.handle("AVTransport", "Pause", {})
        self.assertIn(("set_property", "pause", True), self.r.player.cmds)
        self.r.handle("AVTransport", "Seek", {"Unit": "REL_TIME", "Target": "0:02:00"})
        self.assertIn(("seek", 120.0, "absolute"), self.r.player.cmds)
        self.r.handle("RenderingControl", "SetVolume", {"DesiredVolume": "35"})
        self.assertEqual(self.r.handle("RenderingControl", "GetVolume", {})["CurrentVolume"], 35)
        self.r.handle("AVTransport", "Stop", {})
        self.assertEqual(self.r.handle("AVTransport", "GetTransportInfo", {})["CurrentTransportState"], "STOPPED")

    def test_unknown_action(self):
        self.assertIsNone(self.r.handle("AVTransport", "Nope", {}))

    def test_protocol_info_lists_mime_types(self):
        sink = self.r.handle("ConnectionManager", "GetProtocolInfo", {})["Sink"]
        self.assertIn("http-get:*:video/mp4:*", sink)
        self.assertIn("application/vnd.apple.mpegurl", sink)

    def test_descriptions_are_valid_xml(self):
        xml = ux.device_description("Win & PC", "abc", "http://1.2.3.4:5/")
        ET.fromstring(xml)
        for scpd in ux.SCPD.values():
            ET.fromstring(scpd)

    def test_discoverer_can_read_our_own_description(self):
        xml = ux.device_description("PC", "abc", "http://1.2.3.4:5/").encode()
        dev = SsdpDiscoverer.parse_description(xml, "http://1.2.3.4:5/desc.xml")
        self.assertEqual(dev.name, "PC")
        self.assertEqual(dev.extra["av_url"], "http://1.2.3.4:5/AVTransport/control")
        self.assertIn("rc_url", dev.extra)

    def test_http_endpoints(self):
        self.r._httpd = None
        from http.server import ThreadingHTTPServer
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), self.r._handler())
        self.r.port = httpd.server_address[1]
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        try:
            base = f"http://127.0.0.1:{self.r.port}"
            self.assertIn(b"MediaRenderer", urllib.request.urlopen(base + "/desc.xml").read())
            self.assertIn(b"SetAVTransportURI", urllib.request.urlopen(base + "/AVTransport/scpd.xml").read())
            env = (b'<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/"><s:Body>'
                   b'<u:GetVolume xmlns:u="urn:schemas-upnp-org:service:RenderingControl:1"><InstanceID>0</InstanceID>'
                   b'<Channel>Master</Channel></u:GetVolume></s:Body></s:Envelope>')
            req = urllib.request.Request(base + "/RenderingControl/control", data=env, headers={
                "SOAPAction": '"urn:schemas-upnp-org:service:RenderingControl:1#GetVolume"'})
            self.assertIn(b"<CurrentVolume>100</CurrentVolume>", urllib.request.urlopen(req).read())
        finally:
            httpd.shutdown()
            httpd.server_close()


class AndroidTest(unittest.TestCase):
    def test_parse_devices(self):
        out = ("List of devices attached\n"
               "R58M123 device usb:1-1 product:x model:Pixel_7 device:y transport_id:1\n"
               "192.168.1.5:5555 offline\n"
               "emulator-5554 unauthorized\n")
        self.assertEqual(parse_devices(out), [("R58M123", "Pixel 7")])


if __name__ == "__main__":
    unittest.main()
