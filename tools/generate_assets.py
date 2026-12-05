#!/usr/bin/env python3
"""Generate Nocturne's original TV graphics with Pillow and the standard library."""
import argparse
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
RESAMPLE = Image.Resampling.LANCZOS
SUPERSAMPLE = 4
BLACK = (0, 0, 0, 255)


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
    size = (84, 84)
    # A dark outer edge preserves the warm focus keyline on pale artwork.
    im = flat(size, "#211810", 37)
    im.alpha_composite(flat(size, "#F4D3A9", 36, 1))
    inner = flat(size, "#FFFFFFFF", 32, 5).getchannel("A")
    im.putalpha(ImageChops.subtract(im.getchannel("A"), inner))
    return nine_patch(im, (38, 38), (8, 8))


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
        "panel.9.png": surface((68, 62), 24, "#2B231CFB", "#584636"),
        "panel-lit.9.png": surface((68, 62), 24, "#433327F8", "#9F7F61", 2),
        "pill.9.png": surface((72, 64), 27, "#34291FF8", "#654E3A"),
        "pill-lit.9.png": surface((72, 64), 27, "#554130", "#D9B58F", 2),
        "thumbnail-mask.png": flat((400, 225), "#FFFFFF", 28),
        "focus-outline.9.png": outline(),
    }
    assets.update({f"icons/{name}.png": icon(name) for name in ICONS})
    for path, art in assets.items():
        art.save(images / path, optimize=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    generate(parser.parse_args().root)
