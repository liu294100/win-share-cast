"""Generates assets/app.ico (gradient rounded square with a cast glyph)."""
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[1] / "assets" / "app.ico"


def draw(size=256):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    grad = Image.new("RGBA", (size, size))
    gd = ImageDraw.Draw(grad)
    for y in range(size):
        k = y / size
        gd.line([(0, y), (size, y)], fill=(int(124 - 40 * k), int(108 - 30 * k), 255, 255))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size - 1, size - 1], radius=size // 4, fill=255)
    img.paste(grad, (0, 0), mask)
    d = ImageDraw.Draw(img)
    s, w = size, size // 16
    d.rounded_rectangle([s * .2, s * .24, s * .8, s * .66], radius=s // 20, outline="white", width=w)
    d.line([(s * .4, s * .78), (s * .6, s * .78)], fill="white", width=w)
    for r in (0.12, 0.2):
        d.arc([s * .2 - s * r, s * .66 - s * r, s * .2 + s * r, s * .66 + s * r], 270, 360, fill="white", width=w)
    return img


if __name__ == "__main__":
    OUT.parent.mkdir(exist_ok=True)
    draw().save(OUT, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print("icon ->", OUT)
