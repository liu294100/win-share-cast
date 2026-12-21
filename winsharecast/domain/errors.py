class WinShareCastError(Exception):
    """Base error. `key` is an i18n key, `params` its format arguments."""

    def __init__(self, key: str, **params):
        super().__init__(key)
        self.key = key
        self.params = params


class FfmpegNotFound(WinShareCastError):
    def __init__(self):
        super().__init__("err.ffmpeg")


class DeviceUnavailable(WinShareCastError):
    def __init__(self, detail: str = ""):
        super().__init__("err.device", detail=detail)
