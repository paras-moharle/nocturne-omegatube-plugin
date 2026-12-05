#!/usr/bin/env python3
"""Generate Nocturne's original TV graphics with Pillow and the standard library."""
import argparse
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
INK = "#0A0C12"
RESAMPLE = Image.Resampling.LANCZOS
SUPERSAMPLE = 4
BLACK = (0, 0, 0, 255)
BAYER = (0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5)

# The shader-free ramps use eased stops. Dark tint increases under the large
# type block, holds across it, then clears the right third for the artwork.
HERO_X = ((0, .98), (.20, .956), (.44, .89), (.55, .80), (.68, .40), (.84, 0), (1, 0))
HERO_Y = ((0, 0), (.25, .04), (.44, .28), (.62, .57), (.84, .93), (1, 1))
RAIL_X = ((0, .995), (.50, .985), (.66, .969), (.78, .70), (1, 0))
SHELF_Y = ((0, 0), (.24, .14), (.64, .95), (1, 1))


def ramp(stops, p):
    for (start, low), (end, high) in zip(stops, stops[1:]):
        if p <= end:
            t = (p - start) / (end - start)
            return low + (high - low) * t * t * (3 - 2 * t)
    return stops[-1][1]


def gradient(size, color, opacity):
    """Ordered dither limits quantization error to one alpha step."""
    width, height = size
    data = bytearray()
    rgb = ImageColor.getrgb(color)
    for y in range(height):
        for x in range(width):
            a = opacity(x / (width - 1), y / (height - 1)) * 255
            offset = (BAYER[(y % 4) * 4 + x % 4] + .5) / 16
            data.extend((*rgb, min(255, max(0, math.floor(a + offset)))))
    return Image.frombytes("RGBA", size, bytes(data))


def flat(size, fill, radius, inset=0):
    w, h = size
    n = SUPERSAMPLE
    im = Image.new("RGBA", (w * n, h * n))
    ImageDraw.Draw(im).rounded_rectangle(
        (inset * n, inset * n, (w - inset) * n - 1, (h - inset) * n - 1),
        radius=radius * n, fill=fill,
    )
    return im.resize(size, RESAMPLE)


def nine_patch(body, stretch, padding):
    """Each border carries a single black stretch or content interval."""
    width, height = body.size
    x, y = stretch
    px, py = padding
    result = Image.new("RGBA", (width + 2, height + 2))
    result.paste(body, (1, 1))
    draw = ImageDraw.Draw(result)
    draw.line((x + 1, 0, width - x, 0), fill=BLACK)
    draw.line((0, y + 1, 0, height - y), fill=BLACK)
    draw.line((px + 1, height + 1, width - px, height + 1), fill=BLACK)
    draw.line((width + 1, py + 1, width + 1, height - py), fill=BLACK)
    return result


def surface(size, radius, fill, rim, width=1):
    # AA rim and fill share the same corner center. Both are baked pixels.
    im = flat(size, rim, radius)
    im.alpha_composite(flat(size, fill, radius - width, width))
    fixed = radius + 2
    return nine_patch(im, (fixed, fixed), (radius // 2, radius // 3))


def outline():
    size = (56, 56)
    # Three pixels of silver with a one-pixel graphite separator. Cut out
    # the middle in alpha so even a moving thumbnail remains unobscured.
    im = flat(size, "#0C111B", 17)
    im.alpha_composite(flat(size, "#D2DEFF", 16, 1))
    inner = flat(size, "#FFFFFFFF", 13, 4).getchannel("A")
    alpha = im.getchannel("A")
    im.putalpha(ImageChops.subtract(alpha, inner))
    return nine_patch(im, (21, 21), (6, 6))


def shadow():
    size = (104, 104)
    source = flat(size, "#FFFFFF", 14, 26).getchannel("A")
    source = source.filter(ImageFilter.GaussianBlur(8)).point(lambda p: round(p * .52))
    draw = ImageDraw.Draw(source)
    draw.rectangle((0, 0, 103, 103), outline=0, width=2)
    im = Image.new("RGBA", size, "#030609")
    im.putalpha(source)
    return nine_patch(im, (43, 43), (26, 26))


def icon(name):
    """Draw original matching outline strokes on a 32-unit square."""
    size = 96
    unit = 9
    canvas = Image.new("RGBA", (size * 3, size * 3))
    draw = ImageDraw.Draw(canvas)
    white = "#FFFFFF"
    width = 19

    def coords(points):
        return [(round(x * unit), round(y * unit)) for x, y in points]

    def line(*points):
        ps = coords(points)
        draw.line(ps, fill=white, width=width, joint="curve")
        for x, y in ps:
            r = (width - 1) // 2
            draw.ellipse((x - r, y - r, x + r, y + r), fill=white)

    def circle(x, y, r):
        draw.ellipse((*coords([(x - r, y - r)])[0], *coords([(x + r, y + r)])[0]), outline=white, width=width)

    def arc(x, y, r, start, end):
        draw.arc((*coords([(x - r, y - r)])[0], *coords([(x + r, y + r)])[0]), start, end, fill=white, width=width)

    if name == "home":
        line((4, 14), (16, 4), (28, 14))
        line((7, 13), (7, 27), (13, 27), (13, 20), (19, 20), (19, 27), (25, 27), (25, 13))
    elif name == "search":
        circle(13.5, 13.5, 8.5)
        line((20, 20), (27, 27))
    elif name == "subscriptions":
        line((10, 5), (22, 5))
        line((7, 9), (25, 9))
        line((5, 13), (27, 13), (27, 27), (5, 27), (5, 13))
        line((14, 17), (19, 20), (14, 23), (14, 17))
    elif name == "history":
        arc(16, 16, 11, 211, 185)
        line((5, 5), (5, 14), (13, 14))
        line((16, 10), (16, 16), (21, 19))
    elif name == "music":
        line((13, 23), (13, 8), (26, 5), (26, 20))
        line((13, 13), (26, 10))
        arc(9, 23, 4, 0, 360)
        arc(22, 20, 4, 0, 360)
    elif name == "playlist-play":
        line((5, 8), (24, 8))
        line((5, 14), (20, 14))
        line((5, 20), (14, 20))
        line((20, 19), (27, 23), (20, 27), (20, 19))
    elif name == "account":
        circle(16, 16, 11)
        circle(16, 13, 3.9)
        arc(16, 24, 6.5, 187, 353)
    elif name == "settings":
        pts = []
        for i in range(48):
            angle = i * math.tau / 48
            radius = 11.4 if i % 6 in (1, 2, 3) else 9.1
            pts.append((16 + radius * math.cos(angle), 16 + radius * math.sin(angle)))
        line(*pts, pts[0])
        circle(16, 16, 4)
    else:
        raise ValueError(name)
    return canvas.resize((size, size), RESAMPLE)


ICONS = ("home", "search", "subscriptions", "history", "music", "playlist-play", "account", "settings")


def generate(root):
    images = root / "images"
    (images / "icons").mkdir(parents=True, exist_ok=True)
    assets = {
        "panel.9.png": surface((66, 60), 23, "#161C28F4", "#3A475CDC"),
        "panel-lit.9.png": surface((66, 60), 23, "#29374DED", "#94A9D2", 2),
        "pill.9.png": surface((72, 64), 27, "#202939F2", "#495870"),
        "pill-lit.9.png": surface((72, 64), 27, "#354560FF", "#C2D2F5", 2),
        "rail-chip.9.png": surface((72, 64), 27, "#151F2DF8", "#657694", 2),
        "title-panel.9.png": surface((48, 40), 12, "#0D1320F8", "#657593CA"),
        "thumbnail-mask.png": flat((400, 225), "#FFFFFF", 19),
        "silver-keyline.9.png": outline(),
        "thumbnail-shadow.9.png": shadow(),
        "hero-horizontal.png": gradient((640, 12), INK, lambda x, y: ramp(HERO_X, x)),
        "hero-vertical.png": gradient((12, 360), INK, lambda x, y: ramp(HERO_Y, y)),
        "shelf-left.png": gradient((80, 112), INK, lambda x, y: .93 * (1 - x) ** 1.8 * ramp(SHELF_Y, y)),
        "shelf-right.png": gradient((160, 112), INK, lambda x, y: .91 * x ** 2.3 * ramp(SHELF_Y, y)),
        "shelf-bottom.png": gradient((12, 120), INK, lambda x, y: .99 * ramp(SHELF_Y, y)),
        "rail-gradient.png": gradient((280, 12), "#101620", lambda x, y: ramp(RAIL_X, x)),
    }
    assets.update({f"icons/{name}.png": icon(name) for name in ICONS})
    for path, art in assets.items():
        art.save(images / path, optimize=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    generate(parser.parse_args().root)
