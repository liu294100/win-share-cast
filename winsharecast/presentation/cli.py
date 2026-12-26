"""Command line interface. `winsharecast` without arguments opens the GUI."""
import argparse
import sys
import time

from winsharecast import __version__
from winsharecast.application import CastService, DiscoveryService, MediaService, ReceiveService
from winsharecast.domain import CastOptions, Protocol, ReceiverKind
from winsharecast.domain.errors import WinShareCastError
from winsharecast.i18n import LANGUAGES, get_translator, t


def _pick(devices, keyword):
    if not devices:
        sys.exit(t("status.none"))
    if keyword is None:
        for i, d in enumerate(devices):
            print(f"  {i}. {d}")
        return devices[int(input("> ").strip())]
    if keyword.isdigit() and int(keyword) < len(devices):
        return devices[int(keyword)]
    for d in devices:
        if keyword.lower() in d.name.lower() or keyword == d.address:
            return d
    sys.exit(f"Device not found: {keyword}")


def _err(e: Exception) -> str:
    return t(e.key, **e.params) if isinstance(e, WinShareCastError) else str(e)


def _wait(on_stop):
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        on_stop()
        print(t("status.stopped"))


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="winsharecast", description="Wireless screen casting for Windows")
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("--lang", choices=list(LANGUAGES))
    sub = p.add_subparsers(dest="cmd")
    s = sub.add_parser("scan", help="list receivers")
    s.add_argument("-t", "--timeout", type=float, default=3)
    protocols = [x.value for x in Protocol]
    c = sub.add_parser("cast", help="cast the screen")
    c.add_argument("-d", "--device", help="name keyword / IP / index")
    c.add_argument("-p", "--protocol", choices=protocols)
    c.add_argument("--fps", type=int, default=30)
    c.add_argument("--quality", choices=["smooth", "standard", "hd", "ultra"], default="hd")
    c.add_argument("--audio", help="dshow audio device name (default: what the PC is playing)")
    c.add_argument("--no-audio", action="store_true", help="send the picture only")
    c.add_argument("--monitor", type=int, default=1, help="display number (1, 2...), 0 = all displays merged")
    sub.add_parser("displays", help="list displays")
    m = sub.add_parser("play", help="cast a video file, link or m3u8")
    m.add_argument("source", help="file path or http(s) URL / m3u8")
    m.add_argument("-d", "--device")
    m.add_argument("-p", "--protocol", choices=[x for x in protocols if x != "miracast"])
    r = sub.add_parser("receive", help="receive casts from phones / PCs")
    r.add_argument("kind", choices=[k.value for k in ReceiverKind])
    r.add_argument("-n", "--name", default="WinShareCast")
    pr = sub.add_parser("pair", help="pair with an AirPlay device")
    pr.add_argument("-d", "--device")
    return p


def main(argv=None):
    a = build_parser().parse_args(argv)
    if a.lang:
        get_translator().set_language(a.lang)
    if a.cmd is None:
        from winsharecast.presentation.gui import run
        return run()

    if a.cmd == "displays":
        from winsharecast.infrastructure.display import list_monitors
        print("  0. all displays (merged)")
        for m in list_monitors():
            print(f"  {m.index + 1}. {m.name}  {m.width}x{m.height} @ ({m.x},{m.y}){'  primary' if m.primary else ''}")
        return

    if a.cmd == "receive":
        svc, kind = ReceiveService(), ReceiverKind(a.kind)
        try:
            svc.start(kind, a.name)
        except WinShareCastError as e:
            sys.exit(t("status.failed", err=_err(e)))
        if svc.get(kind).one_shot:
            return
        print(t("recv.started", what=a.kind) + "  (Ctrl+C)")
        return _wait(svc.stop_all)

    discovery = DiscoveryService()
    if a.cmd == "scan":
        for i, d in enumerate(discovery.scan(a.timeout)):
            print(f"  {i}. {d}")
        return

    print(t("status.searching"))
    devices = discovery.scan()
    if a.cmd == "pair":
        from winsharecast.infrastructure.casters import AirPlayCaster
        dev = _pick([d for d in devices if d.protocol is Protocol.AIRPLAY], a.device)
        ok = AirPlayCaster(dev).pair(lambda: input(t("dialog.pin") + ": "))
        print(t("status.paired") if ok else t("status.failed", err="pair"))
        return
    if a.protocol:
        devices = [d for d in devices if d.protocol.value == a.protocol]
    if a.cmd == "play":
        devices = [d for d in devices if d.protocol is not Protocol.MIRACAST]
        dev = _pick(devices, a.device)
        service = MediaService()
        try:
            session = service.start(dev, a.source, lambda label: print(t("media.trying", method=label)))
        except Exception as e:
            sys.exit(t("status.failed", err=_err(e)))
        print(t("media.playing", title=session.source.title, name=dev.name) + "  (Ctrl+C)")
        return _wait(service.stop)

    dev = _pick(devices, a.device)
    service = CastService()
    try:
        service.start(dev, CastOptions(fps=a.fps, quality=a.quality, audio_device=a.audio,
                                       monitor=a.monitor - 1 if a.monitor > 0 else -1,
                                       system_audio=not a.no_audio))
    except Exception as e:
        sys.exit(t("status.failed", err=_err(e)))
    print(t("status.casting", name=dev.name, time="") + "  (Ctrl+C)")
    _wait(service.stop)
