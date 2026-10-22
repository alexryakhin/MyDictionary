#!/usr/bin/env python3
"""Build the site's icons from the app icon's Icon Composer exports (app repo: docs/aso/icon/,
MyDictionaryIcon-iOS-Default.png and -Dark.png, 1024 px with rounded transparent corners).

Tab icons (favicon.ico, favicon-96x96.png, favicon.svg) are the rounded icon; the SVG switches to
the Dark export in dark mode. Home-screen icons (apple-touch-icon, web-app-manifest-*) are
full-bleed squares, because iOS and Android round them themselves and transparent corners would
show as black.

    python3 scripts/build_icons.py
"""
import base64
import io
from pathlib import Path

from PIL import Image

SITE = Path(__file__).resolve().parent.parent
SRC = SITE.parent / "docs" / "aso" / "icon"
OUT = SITE / "favicon"


def load(appearance):
    return Image.open(SRC / f"MyDictionaryIcon-iOS-{appearance}.png").convert("RGBA")


def sized(im, n):
    return im.resize((n, n), Image.LANCZOS)


def square(rounded):
    """Fill the transparent corners with the gradient's color at that height, sampled near the left
    edge (only gradient there; the duck sits in the middle) and clamped inside the rounded corners."""
    out = Image.new("RGBA", rounded.size)
    px = rounded.load()
    x, top, bottom = round(rounded.width * 0.02), round(rounded.height * 0.13), round(rounded.height * 0.87)
    for y in range(rounded.height):
        c = px[x, min(max(y, top), bottom)]
        out.paste(c[:3] + (255,), (0, y, rounded.width, y + 1))
    out.alpha_composite(rounded)
    return out.convert("RGB")


def png64(im):
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode()


def main():
    light, dark = load("Default"), load("Dark")
    sized(light, 96).save(OUT / "favicon-96x96.png", optimize=True)
    for ico in (OUT / "favicon.ico", SITE / "favicon.ico"):
        sized(light, 48).save(ico, sizes=[(16, 16), (32, 32), (48, 48)])
    OUT.joinpath("favicon.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="128" height="128" viewBox="0 0 128 128">'
        '<style>.d{display:none}@media (prefers-color-scheme:dark){.l{display:none}.d{display:inline}}</style>'
        f'<image class="l" width="128" height="128" xlink:href="data:image/png;base64,{png64(sized(light, 128))}"/>'
        f'<image class="d" width="128" height="128" xlink:href="data:image/png;base64,{png64(sized(dark, 128))}"/>'
        '</svg>\n')
    full = square(light)
    for path in (OUT / "apple-touch-icon.png", SITE / "apple-touch-icon.png", SITE / "apple-touch-icon-precomposed.png"):
        sized(full, 180).save(path, optimize=True)
    for n in (192, 512):
        sized(full, n).save(OUT / f"web-app-manifest-{n}x{n}.png", optimize=True)
    print("icons rebuilt from", SRC)


if __name__ == "__main__":
    main()
