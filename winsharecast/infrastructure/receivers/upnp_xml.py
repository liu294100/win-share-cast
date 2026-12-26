"""UPnP description documents for the MediaRenderer."""
from xml.sax.saxutils import escape

AV = "urn:schemas-upnp-org:service:AVTransport:1"
RC = "urn:schemas-upnp-org:service:RenderingControl:1"
CM = "urn:schemas-upnp-org:service:ConnectionManager:1"
I = ("InstanceID",)

# action -> (in args, out args)
AV_ACTIONS = {
    "SetAVTransportURI": (I + ("CurrentURI", "CurrentURIMetaData"), ()),
    "SetNextAVTransportURI": (I + ("NextURI", "NextURIMetaData"), ()),
    "GetMediaInfo": (I, ("NrTracks", "MediaDuration", "CurrentURI", "CurrentURIMetaData", "NextURI",
                         "NextURIMetaData", "PlayMedium", "RecordMedium", "WriteStatus")),
    "GetTransportInfo": (I, ("CurrentTransportState", "CurrentTransportStatus", "CurrentSpeed")),
    "GetPositionInfo": (I, ("Track", "TrackDuration", "TrackMetaData", "TrackURI", "RelTime", "AbsTime",
                            "RelCount", "AbsCount")),
    "GetDeviceCapabilities": (I, ("PlayMedia", "RecMedia", "RecQualityModes")),
    "GetTransportSettings": (I, ("PlayMode", "RecQualityMode")),
    "Stop": (I, ()), "Play": (I + ("Speed",), ()), "Pause": (I, ()),
    "Seek": (I + ("Unit", "Target"), ()),
    "Next": (I, ()), "Previous": (I, ()),
    "GetCurrentTransportActions": (I, ("Actions",)),
}
RC_ACTIONS = {
    "GetVolume": (I + ("Channel",), ("CurrentVolume",)),
    "SetVolume": (I + ("Channel", "DesiredVolume"), ()),
    "GetMute": (I + ("Channel",), ("CurrentMute",)),
    "SetMute": (I + ("Channel", "DesiredMute"), ()),
    "ListPresets": (I, ("CurrentPresetNameList",)),
}
CM_ACTIONS = {
    "GetProtocolInfo": ((), ("Source", "Sink")),
    "GetCurrentConnectionIDs": ((), ("ConnectionIDs",)),
    "GetCurrentConnectionInfo": (("ConnectionID",), ("RcsID", "AVTransportID", "ProtocolInfo",
                                                    "PeerConnectionManager", "PeerConnectionID",
                                                    "Direction", "Status")),
}

SINK_MIMES = ["video/mp4", "video/mpeg", "video/mp2t", "video/x-matroska", "video/webm", "video/quicktime",
              "video/x-msvideo", "video/x-flv", "video/x-ms-wmv", "application/vnd.apple.mpegurl",
              "application/x-mpegurl", "audio/mpeg", "audio/mp4", "audio/aac", "audio/flac", "audio/wav",
              "audio/x-wav", "audio/ogg"]
SINK = ",".join(f"http-get:*:{m}:*" for m in SINK_MIMES)


def _scpd(actions: dict, evented: bool = True) -> str:
    names = sorted({a for ins, outs in actions.values() for a in ins + outs})
    out = ['<?xml version="1.0"?><scpd xmlns="urn:schemas-upnp-org:service-1-0">'
           '<specVersion><major>1</major><minor>0</minor></specVersion><actionList>']
    for action, (ins, outs) in actions.items():
        out.append(f"<action><name>{action}</name><argumentList>")
        for a in ins:
            out.append(f"<argument><name>{a}</name><direction>in</direction>"
                       f"<relatedStateVariable>A_ARG_TYPE_{a}</relatedStateVariable></argument>")
        for a in outs:
            out.append(f"<argument><name>{a}</name><direction>out</direction>"
                       f"<relatedStateVariable>A_ARG_TYPE_{a}</relatedStateVariable></argument>")
        out.append("</argumentList></action>")
    out.append('</actionList><serviceStateTable>')
    if evented:
        out.append('<stateVariable sendEvents="yes"><name>LastChange</name><dataType>string</dataType></stateVariable>')
    for n in names:
        out.append(f'<stateVariable sendEvents="no"><name>A_ARG_TYPE_{n}</name><dataType>string</dataType></stateVariable>')
    out.append("</serviceStateTable></scpd>")
    return "".join(out)


SCPD = {"AVTransport": _scpd(AV_ACTIONS), "RenderingControl": _scpd(RC_ACTIONS),
        "ConnectionManager": _scpd(CM_ACTIONS, evented=False)}

AVT_EVENT_NS = "urn:schemas-upnp-org:metadata-1-0/AVT/"
RCS_EVENT_NS = "urn:schemas-upnp-org:metadata-1-0/RCS/"


def last_change(ns: str, values: dict) -> str:
    """LastChange event body (the inner XML that UPnP controllers parse)."""
    items = []
    for key, val in values.items():
        attr = ' channel="Master"' if key in ("Volume", "Mute") else ""
        items.append(f'<{key}{attr} val="{escape(str(val), {chr(34): "&quot;"})}"/>')
    return f'<Event xmlns="{ns}"><InstanceID val="0">{"".join(items)}</InstanceID></Event>'


def propertyset(event_xml: str) -> bytes:
    return ('<?xml version="1.0" encoding="utf-8"?>'
            '<e:propertyset xmlns:e="urn:schemas-upnp-org:event-1-0"><e:property>'
            f'<LastChange>{escape(event_xml)}</LastChange></e:property></e:propertyset>').encode()


def device_description(name: str, uuid: str, base: str) -> str:
    def svc(short, stype):
        return (f"<service><serviceType>{stype}</serviceType><serviceId>urn:upnp-org:serviceId:{short}</serviceId>"
                f"<SCPDURL>/{short}/scpd.xml</SCPDURL><controlURL>/{short}/control</controlURL>"
                f"<eventSubURL>/{short}/event</eventSubURL></service>")
    return ('<?xml version="1.0"?><root xmlns="urn:schemas-upnp-org:device-1-0" '
            'xmlns:dlna="urn:schemas-dlna-org:device-1-0">'
            '<specVersion><major>1</major><minor>0</minor></specVersion>'
            f'<URLBase>{base}</URLBase><device>'
            '<deviceType>urn:schemas-upnp-org:device:MediaRenderer:1</deviceType>'
            '<dlna:X_DLNADOC>DMR-1.50</dlna:X_DLNADOC>'
            f'<friendlyName>{escape(name)}</friendlyName><manufacturer>WinShareCast</manufacturer>'
            '<manufacturerURL>https://github.com/liu294100/win-share-cast</manufacturerURL>'
            '<modelDescription>WinShareCast Media Renderer</modelDescription>'
            '<modelName>WinShareCast</modelName><modelNumber>1</modelNumber>'
            f'<serialNumber>{uuid[:8]}</serialNumber><UDN>uuid:{uuid}</UDN>'
            '<iconList><icon><mimetype>image/png</mimetype><width>256</width><height>256</height>'
            '<depth>32</depth><url>/icon.png</url></icon></iconList><serviceList>'
            + svc("AVTransport", AV) + svc("RenderingControl", RC) + svc("ConnectionManager", CM)
            + '</serviceList></device></root>')
