#!/usr/bin/env python3
"""Build the website's section pictures from the App Store screenshot scenes.

Each section shows one transparent WebP scene of real 7.0 UI from that language's store, the same scenes the
App Store sets use (docs/aso/screenshots/make_scenes_7.py): iPhones, the iPhone Duo (folded and open) and the
Mac, with Pip. This file also holds the picture helpers make_scenes_7.py builds those scenes with (phone,
place, duck). Build the scenes first: `python3 make_scenes_7.py <store>` and `--duo <store>`.

    python3 scripts/build_images.py            # English and every language
    python3 scripts/build_images.py ja ko      # just these
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

SITE = Path(__file__).resolve().parent.parent
ASO = SITE.parent / "docs" / "aso"
CAPTURES = ASO / "screenshots" / "source" / "captures-7.0" / "iphone"
FRAME = ASO / "screenshots" / "source" / "app" / "iphone-frame.png"
DUCKS = ASO / "DuckPNG"
OUT = SITE / "images" / "site"

# Site language → App Store store whose 7.0 captures it shows.
STORES = {"en": "en-US", "ar": "ar-SA", "de": "de-DE", "es": "es-ES", "fr": "fr-FR", "hr": "hr",
          "ja": "ja", "ko": "ko", "ru": "ru", "uk": "uk"}

# The iPhone frame is 980 × 2000 with the screen at (50, 44), 880 × 1912, corner radius 110.
SCREEN = (50, 44, 880, 1912, 110)
INK = (27, 23, 18)

# Section picture: (scene folder under docs/aso/screenshots/source/, scene). Saved 1440 px wide at @2x.
SCENES_ROOT = ASO / "screenshots" / "source"
PICTURES = {
    "hero": ("scenes7-duo-inner-landscape", "today"),
    "capture": ("scenes7", "capture"),
    "definitions": ("scenes7-duo-inner-landscape", "definitions"),
    "games": ("scenes7-duo-inner-portrait", "games"),
    "progress": ("scenes7", "progress"),
    "pip": ("scenes7-duo-outer", "pip"),
    "mac": ("scenes7-mac", "pip"),
}
WIDTH_2X = 1440

# The 6.x-era iPhone-only layouts (kept for reference; the site now uses PICTURES):
# (capture, x, y, phone width) back to front, then Pip.
SCENES = {
    "hero": {"size": (1440, 1640), "phones": [("01-today", 40, 40, 620), ("04-word", 560, 150, 740)],
             "duck": ("my-dictionary-duck", 1010, 1190, 420)},
    "capture": {"size": (1440, 1640), "phones": [("06-discover", 40, 40, 620), ("03-words", 560, 150, 740)]},
    "definitions": {"size": (1440, 1600), "phones": [("15-add-word", 330, 30, 760)],
                    "duck": ("searching-duck", 40, 1030, 420)},
    "games": {"size": (1440, 1640), "phones": [("12-game-mini_crossword", 40, 40, 620), ("11-game-match_pairs", 560, 150, 740)]},
    "progress": {"size": (1440, 1600), "phones": [("13-progress", 330, 30, 760)],
                 "duck": ("celebrating-duck", 1000, 1080, 440)},
    "pip": {"size": (1440, 1600), "phones": [("14-pip", 330, 30, 760)],
            "duck": ("question-duck", 20, 1050, 440)},
}


def load(path):
    return Image.open(path).convert("RGBA")


def phone(capture, width):
    """A 7.0 capture inside the iPhone frame, `width` px wide."""
    frame = load(FRAME)
    x, y, w, h, r = SCREEN
    body = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    ImageDraw.Draw(body).rounded_rectangle((x, y, x + w, y + h), 140, fill=(0, 0, 0, 255))
    screen = load(capture).resize((round(w), round(h)), Image.LANCZOS)
    mask = Image.new("L", screen.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, screen.width - 1, screen.height - 1), r, fill=255)
    body.paste(screen, (round(x), round(y)), mask)
    body.alpha_composite(frame)
    return body.resize((width, round(width * frame.height / frame.width)), Image.LANCZOS)


def place(canvas, layer, x, y, shadow=0.24, blur=40, offset=30):
    """Composite a layer with a soft drop shadow under it."""
    a = layer.getchannel("A").point(lambda v: v * shadow)
    sh = Image.new("RGBA", layer.size, INK + (0,))
    sh.putalpha(a)
    pad = blur * 3
    big = Image.new("RGBA", (layer.width + pad * 2, layer.height + pad * 2), (0, 0, 0, 0))
    big.alpha_composite(sh, (pad, pad))
    big = big.filter(ImageFilter.GaussianBlur(blur))
    canvas.alpha_composite(big, (x - pad, y - pad + offset), )
    canvas.alpha_composite(layer, (x, y))


def duck(name, width):
    d = load(DUCKS / f"{name}.png")
    return d.resize((width, round(width * d.height / d.width)), Image.LANCZOS)


def save(canvas, name, folder=None):
    out = OUT / folder if folder else OUT
    out.mkdir(parents=True, exist_ok=True)
    canvas.save(out / f"{name}@2x.webp", "WEBP", quality=86, method=6)
    half = canvas.resize((canvas.width // 2, canvas.height // 2), Image.LANCZOS)
    half.save(out / f"{name}.webp", "WEBP", quality=86, method=6)


MARGIN = 24  # transparent room kept around the drawn scene, past its softest shadow


def scene(store, spec):
    """Lay the scene out on a roomy canvas, then crop to everything drawn (shadows included),
    so no phone, duck or shadow is ever cut by the picture's edge."""
    pad = 400
    canvas = Image.new("RGBA", (spec["size"][0] + pad * 2, spec["size"][1] + pad * 2), (0, 0, 0, 0))
    for capture, x, y, w in spec["phones"]:
        place(canvas, phone(CAPTURES / store / f"{capture}.png", w), x + pad, y + pad)
    if "duck" in spec:
        name, x, y, w = spec["duck"]
        place(canvas, duck(name, w), x + pad, y + pad, shadow=0.16, blur=24, offset=16)
    box = canvas.getchannel("A").point(lambda v: 255 if v > 2 else 0).getbbox()
    box = (box[0] - MARGIN, box[1] - MARGIN, box[2] + MARGIN, box[3] + MARGIN)
    out = canvas.crop(box)
    # even dimensions, so the 1× picture is exactly half the 2×
    return out.crop((0, 0, out.width - out.width % 2, out.height - out.height % 2))


def picture_from_scene(store, folder, name):
    """A shared-box scene cropped to what it draws (its box is the union of a whole device set), @2x width."""
    im = load(SCENES_ROOT / folder / store / f"{name}.png")
    box = im.getchannel("A").point(lambda v: 255 if v > 2 else 0).getbbox()
    im = im.crop((box[0] - MARGIN, box[1] - MARGIN, box[2] + MARGIN, box[3] + MARGIN))
    height = round(im.height * WIDTH_2X / im.width)
    im = im.resize((WIDTH_2X, height - height % 2), Image.LANCZOS)
    return im


def og(hero):
    """The 1200 × 630 share picture: the English headline beside the hero scene."""
    card = Image.new("RGB", (1200, 630), (246, 241, 231))
    heavy = ImageFont.truetype("/Library/Fonts/SF-Pro-Display-Heavy.otf", 92)
    serif = ImageFont.truetype("/System/Library/Fonts/NewYorkItalic.ttf", 98)
    d = ImageDraw.Draw(card)
    d.text((64, 150), "Make every", font=heavy, fill=INK)
    d.text((64, 252), "word", font=heavy, fill=INK)
    w = d.textlength("word ", font=heavy)
    d.text((64 + w, 246), "yours", font=serif, fill=(26, 118, 59))
    d.text((66, 400), "My Dictionary · iPhone, iPad and Mac", font=ImageFont.truetype("/Library/Fonts/SF-Pro-Display-Semibold.otf", 30), fill=(103, 94, 83))
    h = hero.resize((round(hero.width * 600 / hero.height), 600), Image.LANCZOS)
    card.paste(h, (1200 - h.width - 10, 40), h)
    card.save(OUT / "og.jpg", quality=88)


def main():
    langs = sys.argv[1:] or list(STORES)
    for lang in langs:
        store = STORES[lang]
        for name, (folder, scene_name) in PICTURES.items():
            canvas = picture_from_scene(store, folder, scene_name)
            save(canvas, name, folder=None if lang == "en" else lang)
            if lang == "en" and name == "hero":
                og(canvas)
        print(f"{lang}: {', '.join(PICTURES)} from {store}")
    if "en" in langs:
        duck("my-dictionary-duck", 300).save(OUT / "duck.webp", "WEBP", quality=85, method=6)


if __name__ == "__main__":
    main()
