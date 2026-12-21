"""Maps protocols to concrete casters (dependency wiring)."""
from winsharecast.domain import Caster, Device, Protocol
from winsharecast.infrastructure.casters import AirPlayCaster, ChromecastCaster, DlnaCaster, MiracastCaster

CASTERS: dict[Protocol, type[Caster]] = {
    Protocol.DLNA: DlnaCaster,
    Protocol.AIRPLAY: AirPlayCaster,
    Protocol.CHROMECAST: ChromecastCaster,
    Protocol.MIRACAST: MiracastCaster,
}


def caster_for(device: Device) -> Caster:
    return CASTERS[device.protocol](device)
