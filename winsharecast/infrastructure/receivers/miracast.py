"""Windows "Wireless display" (Miracast receiver) settings page."""
import subprocess

from winsharecast.domain import Receiver, ReceiverKind


class MiracastReceiver(Receiver):
    kind = ReceiverKind.MIRACAST
    one_shot = True

    @property
    def running(self) -> bool:
        return False

    def start(self, name: str) -> None:
        subprocess.Popen(["explorer.exe", "ms-settings:project"])

    def stop(self) -> None:
        pass
