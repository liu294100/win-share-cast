class WinShareCastError(Exception):
    """Base error. `key` is an i18n key, `params` its format arguments."""

    def __init__(self, key: str, **params):
        super().__init__(key)
        self.key = key
        self.params = params


class FfmpegNotFound(WinShareCastError):
    def __init__(self):
        super().__init__("err.ffmpeg")


class ToolNotFound(WinShareCastError):
    def __init__(self, tool: str):
        super().__init__("err.tool", tool=tool)


class DeviceUnavailable(WinShareCastError):
    def __init__(self, detail: str = ""):
        super().__init__("err.device", detail=detail)


class UnsupportedFeature(WinShareCastError):
    def __init__(self, feature: str):
        super().__init__("err.unsupported", feature=feature)


class InvalidSource(WinShareCastError):
    def __init__(self, detail: str = ""):
        super().__init__("err.source", detail=detail)


class MediaPlaybackFailed(WinShareCastError):
    def __init__(self, detail: str = ""):
        super().__init__("err.media", detail=detail)


class NoAndroidDevice(WinShareCastError):
    def __init__(self):
        super().__init__("err.no_android")


class ReceiverFailed(WinShareCastError):
    def __init__(self, detail: str = ""):
        super().__init__("err.receiver", detail=detail)


class BonjourStopped(WinShareCastError):
    def __init__(self):
        super().__init__("err.bonjour_stopped")


class BonjourMissing(WinShareCastError):
    def __init__(self):
        super().__init__("err.bonjour")
