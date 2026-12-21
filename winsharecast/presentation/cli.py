"""Command line interface. `winsharecast` without arguments opens the GUI."""
import argparse
import sys
import time

from winsharecast import __version__
from winsharecast.application import CastService, DiscoveryService
from winsharecast.domain import CastOptions, Protocol
from winsharecast.domain.errors import WinShareCastError
from winsharecast.i18n import LANGUAGES, get_translator, t


def _pick(devices, keyword):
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


def main(argv=None):
    p = argparse.ArgumentParser(prog="winsharecast", description="Wireless screen casting for Windows")
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("--lang", choices=list(LANGUAGES))
    sub = p.add_subparsers(dest="cmd")
    s = sub.add_parser("scan", help="list receivers")
    s.add_argument("-t", "--timeout", type=float, default=3)
    c = sub.add_parser("cast", help="cast the screen")
    c.add_argument("-d", "--device", help="name keyword / IP / index")
    c.add_argument("-p", "--protocol", choices=[x.value for x in Protocol])
    c.add_argument("--fps", type=int, default=30)
    c.add_argument("--quality", choices=["smooth", "standard", "hd", "ultra"], default="hd")
    c.add_argument("--audio", help="dshow audio device name")
    pr = sub.add_parser("pair", help="pair with an AirPlay device")
    pr.add_argument("-d", "--device")
    a = p.parse_args(argv)

    if a.lang:
        get_translator().set_language(a.lang)
    if a.cmd is None:
        from winsharecast.presentation.gui import run
        return run()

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
    if not devices:
        sys.exit(t("status.none"))
    dev = _pick(devices, a.device)
    service = CastService()
    try:
        service.start(dev, CastOptions(fps=a.fps, quality=a.quality, audio_device=a.audio))
    except WinShareCastError as e:
        sys.exit(t("status.failed", err=t(e.key, **e.params)))
    print(t("status.casting", name=dev.name, time="") + "  (Ctrl+C)")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        service.stop()
        print(t("status.stopped"))
