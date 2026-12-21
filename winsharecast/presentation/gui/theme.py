"""Design tokens."""
FONT = "Segoe UI"
FONT_CJK = {"zh-CN": "Microsoft YaHei UI", "ja": "Yu Gothic UI", "ko": "Malgun Gothic", "th": "Leelawadee UI"}

BG = "#0B0D14"
SURFACE = "#141724"
SURFACE_2 = "#1C2032"
SURFACE_HOVER = "#232842"
BORDER = "#2A2F45"
ACCENT = "#7C6CFF"
ACCENT_HOVER = "#6A5AF0"
ACCENT_SOFT = "#251F4D"
TEXT = "#EEF0F7"
MUTED = "#8C92AB"
SUCCESS = "#34D399"
DANGER = "#F87171"
DANGER_BG = "#3B1F27"

PROTOCOL_STYLE = {
    "dlna": ("📺", "#2DD4BF"),
    "airplay": ("🍎", "#E5E7EB"),
    "chromecast": ("📡", "#FBBF24"),
    "miracast": ("🖥", "#60A5FA"),
}


def font_family(lang: str) -> str:
    return FONT_CJK.get(lang, FONT)
