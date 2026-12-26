"""HTTP headers some video CDNs require before they serve a file (anti-hotlinking)."""
from urllib.parse import urlparse

BROWSER_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
              "Chrome/124.0 Safari/537.36")

RULES = [
    (("bilivideo", "bilibili", "hdslb", "acgvideo", "akamaized.net"),
     "https://www.bilibili.com/", "Bilibili Freedoooooom/MarkII"),
    (("qq.com", "gtimg", "qqvideo", "tc.qq"), "https://v.qq.com/", BROWSER_UA),
    (("iqiyi", "qy.net", "iq.com"), "https://www.iqiyi.com/", BROWSER_UA),
    (("youku", "ykimg", "alikunlun", "cibntv"), "https://v.youku.com/", BROWSER_UA),
    (("mgtv", "hitv"), "https://www.mgtv.com/", BROWSER_UA),
    (("douyin", "bytecdn", "snssdk", "ixigua", "zjcdn"), "https://www.douyin.com/", BROWSER_UA),
]


def headers_for(url: str) -> tuple[str, list[str]]:
    """Returns (user_agent, extra header lines)."""
    host = (urlparse(url).hostname or "").lower()
    for needles, referer, ua in RULES:
        if any(n in host for n in needles):
            return ua, [f"Referer: {referer}"]
    return BROWSER_UA, []
