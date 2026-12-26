"""Use case: let phones and other computers cast to this PC."""
from winsharecast.domain import Receiver, ReceiverKind
from winsharecast.infrastructure.receivers import (AndroidReceiver, DlnaRenderer, MiracastReceiver,
                                                  UxPlayReceiver, adb_connect, adb_devices, adb_mdns, adb_pair,
                                                  adb_wifi_from_usb, auto_connect)

FACTORIES = {
    ReceiverKind.AIRPLAY: UxPlayReceiver,
    ReceiverKind.DLNA: DlnaRenderer,
    ReceiverKind.ANDROID: AndroidReceiver,
    ReceiverKind.MIRACAST: MiracastReceiver,
}


class ReceiveService:
    def __init__(self):
        self._receivers: dict[ReceiverKind, Receiver] = {}

    def get(self, kind: ReceiverKind) -> Receiver:
        if kind not in self._receivers:
            self._receivers[kind] = FACTORIES[kind]()
        return self._receivers[kind]

    def is_running(self, kind: ReceiverKind) -> bool:
        r = self._receivers.get(kind)
        return bool(r and r.running)

    def start(self, kind: ReceiverKind, name: str, **options) -> None:
        r = self.get(kind)
        if kind is ReceiverKind.ANDROID:
            r.serial = options.get("serial")
        if r.running:
            r.stop()
        r.start(name)

    def stop(self, kind: ReceiverKind) -> None:
        r = self._receivers.get(kind)
        if r:
            r.stop()

    def stop_all(self) -> None:
        for r in self._receivers.values():
            try:
                r.stop()
            except Exception:
                pass

    # Android helpers
    @staticmethod
    def android_devices():
        return adb_devices()

    @staticmethod
    def android_connect(address: str) -> str:
        return adb_connect(address)

    @staticmethod
    def android_pair(address: str, code: str) -> str:
        return adb_pair(address, code)

    @staticmethod
    def android_discover() -> dict[str, list[str]]:
        """Phones on the LAN with Wireless debugging open (pairing / connect addresses)."""
        return adb_mdns()

    @staticmethod
    def android_auto_connect() -> list[str]:
        return auto_connect()

    @staticmethod
    def android_usb_to_wifi(serial: str) -> str:
        return adb_wifi_from_usb(serial)
