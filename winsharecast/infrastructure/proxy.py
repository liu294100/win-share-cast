"""Optional HTTP proxy for child processes that fetch internet video (UxPlay/YouTube, mpv, ffmpeg)."""
import os
import re

from .settings import Settings

NO_PROXY = "localhost,127.0.0.1,::1,.local,10.0.0.0/8,172.16.0.0/12,192.168.0.0/16"
_VALID = re.compile(r"^[\w.\-]+:\d{2,5}$")


def valid(address: str) -> bool:
    return bool(_VALID.match(address.strip()))


def proxy_url() -> str | None:
    s = Settings.load()
    addr = s.proxy.strip().removeprefix("http://").removeprefix("https://")
    return f"http://{addr}" if s.proxy_enabled and valid(addr) else None


def child_env() -> dict:
    env = os.environ.copy()
    url = proxy_url()
    if url:
        for k in ("http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY"):
            env[k] = url
        env["no_proxy"] = env["NO_PROXY"] = NO_PROXY
    return env
