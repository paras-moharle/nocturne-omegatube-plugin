#!/usr/bin/env python3
"""Validate the Nocturne SDK 1.0 profile, its TV geometry and runtime archive."""
import argparse
import io
import json
import math
import re
import stat
from pathlib import Path, PurePosixPath
from zipfile import BadZipFile, ZIP_DEFLATED, ZIP_STORED, ZipFile

from PIL import Image, ImageColor

ROOT = Path(__file__).resolve().parents[1]
JSON_FILES = frozenset(("plugin.json", "theme.json", "cards.json", "home.json", "rail.json", "strings.json"))
LICENSE_ENTRY = "LICENSE.txt"
TOKENS = frozenset("""
    background pageTint surface surfaceHigh surfaceFocused cardInfo cardInfoFocused
    cardTextFocused accent text textDim textMuted scrim panel panelLine success
    glassButton glassPanel glassHigh icon iconDim iconFocused textFocusedDim
""".split())
ICONS = frozenset("home search subscriptions history music playlist_play set_account settings".split())
MAX_ZIP = 20 << 20
MAX_JSON = 1 << 20
BUDGET = 160 << 10
DESIGN_WIDTH = 1920
DESIGN_HEIGHT = 1080
SHELF_THUMB_TOP = 64 + 16  # FeedRow's titled strip and card offsets


class Invalid(ValueError):
    """Package or design contract violation."""


def check(ok, message):
    if not ok:
        raise Invalid(message)


def keys(obj, required, optional=()):
    check(isinstance(obj, dict), "expected a JSON object")
    required, optional = set(required), set(optional)
    unknown = sorted(obj.keys() - required - optional)
    missing = sorted(required - obj.keys())
    check(not unknown and not missing, f"missing keys {missing}; unknown keys {unknown}")


def number(obj, name, lower, upper, kind=int):
    value = obj[name]
    types = (int,) if kind is int else (int, float)
    check(type(value) in types and math.isfinite(value) and lower <= value <= upper,
          f"{name} must be a {kind.__name__} from {lower} to {upper}")


def flag(obj, name):
    check(type(obj[name]) is bool, f"{name} must be a boolean")


def choice(value, allowed, label):
    check(isinstance(value, str) and value in allowed, f"unsupported {label}: {value!r}")


def color(value, label, references=False):
    check(isinstance(value, str) and (bool(re.fullmatch(r"#[0-9a-fA-F]{6}(?:[0-9a-fA-F]{2})?", value))
          or references and value in TOKENS), f"{label} has invalid color or token {value!r}")


def unique(pairs):
    out = {}
    for key, value in pairs:
        check(key not in out, f"duplicate JSON key: {key}")
        out[key] = value
    return out


def json_file(name, raw):
    check(len(raw) <= MAX_JSON, f"{name} exceeds 1 MiB")
    obj = json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                     parse_constant=lambda value: check(False, f"invalid JSON constant {value}"))

    def depth(node, level):
        check(level <= 128, f"{name} exceeds 128 JSON levels")
        if isinstance(node, dict):
            for item in node.values():
                depth(item, level + 1)
        elif isinstance(node, list):
            for item in node:
                depth(item, level + 1)

    depth(obj, 0)
    return obj


def path_ok(name):
    return (
        isinstance(name, str) and len(name) <= 200 and
        (name in JSON_FILES or name == LICENSE_ENTRY or
         bool(re.fullmatch(r"images/(?:icons/)?[a-z0-9][a-z0-9.-]{0,55}\.png", name))) and
        all(".." not in part and 0 < len(part) <= 64 for part in name.split("/")) and
        len(PurePosixPath(name).parts) <= 7
    )


def nine_patch(im, name):
    w, h = im.size
    pixel = im.load()
    transparent, marker = (0, 0, 0, 0), (0, 0, 0, 255)
    check(all(pixel[x, y] == transparent for x in (0, w - 1) for y in (0, h - 1)),
          f"{name}: nine-patch corners must be transparent")
    borders = (
        [pixel[x, 0] for x in range(1, w - 1)],
        [pixel[0, y] for y in range(1, h - 1)],
        [pixel[x, h - 1] for x in range(1, w - 1)],
        [pixel[w - 1, y] for y in range(1, h - 1)],
    )
    for line in borders:
        positions = [i for i, p in enumerate(line) if p == marker]
        check(all(p in (transparent, marker) for p in line) and len(positions) >= 3
              and positions == list(range(positions[0], positions[-1] + 1))
              and positions[0] > 0 and positions[-1] < len(line) - 1,
              f"{name}: invalid nine-patch stretch or padding marker")
    return im.crop((1, 1, w - 1, h - 1))


def manifest(doc, translations):
    keys(doc, ("id", "name", "version", "author", "description", "sdk"), ("homepage", "update", "preview"))
    check(isinstance(doc["id"], str) and len(doc["id"]) <= 100 and
          re.fullmatch(r"[a-z0-9]+(?:\.[a-z0-9_-]+){1,6}", doc["id"]), "invalid plugin id")
    check(doc["sdk"] == "1.0", "Nocturne requires SDK 1.0")
    check(isinstance(doc["version"], str) and re.fullmatch(r"(?:0|[1-9]\d{0,5})(?:\.(?:0|[1-9]\d{0,5})){2}",
                                                          doc["version"]), "version must use MAJOR.MINOR.PATCH")
    keys(translations, ("en",), tuple(k for k in translations if k != "en") if isinstance(translations, dict) else ())
    limits = {"name": 40, "author": 40, "description": 300}
    refs = {}
    for attr, limit in limits.items():
        value = doc[attr]
        check(isinstance(value, str) and 0 < len(value) <= limit and value.strip(), f"invalid {attr}")
        if value.startswith("@"):
            token = value[1:]
            check(bool(re.fullmatch(r"[a-z][a-z0-9_-]*", token)), f"invalid translation reference {value!r}")
            refs[token] = limit
    for locale, trans in translations.items():
        check(bool(re.fullmatch(r"[a-z]{2,3}(?:-[A-Z]{2})?", locale)), f"invalid locale {locale}")
        keys(trans, refs if locale == "en" else (), refs)
        for token, value in trans.items():
            check(isinstance(value, str) and value.strip() and len(value) <= refs[token],
                  f"invalid {locale}.{token}")
    for key in ("homepage", "update"):
        if key in doc:
            check(isinstance(doc[key], str) and bool(re.fullmatch(r'https://[^\s"]{1,491}', doc[key])),
                  f"{key} must be an HTTPS URL")


def composited(fg, bg):
    a = fg[3] / 255
    return tuple(round(fg[i] * a + bg[i] * (1 - a)) for i in range(3)) + (255,)


def contrast(left, right):
    def luminance(rgb):
        values = [v / 255 for v in rgb[:3]]
        return sum(w * (v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4)
                   for v, w in zip(values, (.2126, .7152, .0722)))
    hi, lo = sorted((luminance(left), luminance(right)), reverse=True)
    return (hi + .05) / (lo + .05)


def geometry(home, rail, cards):
    rows = home["rows"]
    classic = cards["classic"]
    width, gap = rows["cardWidth"], rows["cardGap"]
    height = width * 9 // 16 + classic["boxHeight"]
    zoom = classic["focusScale"]
    zoom_w, zoom_h = width * zoom, height * zoom
    grow_x = (zoom_w - width) / 2
    left = rail["width"] + 20 + rows["inset"]
    check(zoom <= 1.09 and gap - grow_x >= 12, "focused card collides with its neighbor")
    check(rows["inset"] - grow_x >= 14, "focused card can clip at the feed's left edge")
    check(left + 3 * width + 2 * gap + grow_x <= DESIGN_WIDTH - 22,
          "three shelf cards must fit with right-side clearance")
    focus_bottom = SHELF_THUMB_TOP + height + (zoom_h - height) / 2
    check(focus_bottom <= rows["rowHeight"] and
          rows["top"] + rows["rowHeight"] + focus_bottom <= DESIGN_HEIGHT,
          "two shelves must fit with clear focus")
    dimensions = {"shelf": (width, height, round(zoom_w, 1), round(zoom_h, 1))}
    grid_left = home["grid"]["left"] if home["grid"]["left"] >= 0 else rail["width"] + 20
    grid_w = (DESIGN_WIDTH - grid_left - 2 * 30 - 3 * 34) // 4
    grid_h = grid_w * 9 // 16 + classic["boxHeight"]
    gzoom = classic["focusScale"]
    check(gzoom <= 1.09 and (gzoom - 1) * grid_w / 2 < 30 and (gzoom - 1) * grid_h / 2 < 30
          and home["grid"]["top"] + 30 + grid_h * gzoom < DESIGN_HEIGHT, "native classic grid focus can clip")
    dimensions["grid"] = (grid_w, grid_h, round(grid_w * gzoom, 1), round(grid_h * gzoom, 1))
    check(rail["openWidth"] >= 320 and rail["width"] >= 98, "drawer width can clip icons or labels")
    return dimensions


def validate(files):
    check(JSON_FILES <= files.keys(), "missing runtime JSON files")
    check(files.get(LICENSE_ENTRY) == (ROOT / "LICENSE").read_bytes(), "missing or incorrect MIT license notice")
    check(all(path_ok(name) for name in files), "unexpected or unsafe runtime path")
    check(sum(map(len, files.values())) <= BUDGET, "Nocturne exceeds its 160 KiB runtime payload budget")
    docs = {name.removesuffix(".json"): json_file(name, files[name]) for name in sorted(JSON_FILES)}
    manifest(docs["plugin"], docs["strings"])
    assets = {}

    def asset(path, kind):
        check(isinstance(path, str) and path_ok(path) and path.startswith("images/") and path in files,
              f"missing or unsafe image: {path}")
        check(path.endswith(".9.png") == (kind == "patch"), f"{path}: wrong nine-patch filename")
        if path in assets:
            return assets[path]
        with Image.open(io.BytesIO(files[path])) as opened:
            check(opened.format == "PNG" and opened.mode == "RGBA" and
                  4 <= opened.width <= 640 and 4 <= opened.height <= 400 and
                  not getattr(opened, "is_animated", False), f"{path}: expected a small static RGBA PNG")
            opened.verify()
        with Image.open(io.BytesIO(files[path])) as opened:
            im = opened.copy()
        alpha = im.getchannel("A")
        check(alpha.getextrema()[0] < alpha.getextrema()[1], f"{path}: image has no alpha variation")
        if kind == "patch":
            im = nine_patch(im, path)
        if kind == "mask":
            check(im.width * 9 == im.height * 16 and alpha.getextrema() == (0, 255)
                  and alpha.getpixel((0, 0)) == 0 and alpha.getpixel((im.width // 2, im.height // 2)) == 255,
                  f"{path}: bad 16:9 mask")
        if kind == "icon":
            check(im.size == (96, 96) and alpha.getextrema() == (0, 255)
                  and alpha.getbbox() is not None and all(p[:3] == (255, 255, 255) for p in im.get_flattened_data() if p[3] > 0),
                  f"{path}: expected a white alpha icon at 96×96")
        assets[path] = im
        return im

    theme = docs["theme"]
    keys(theme, ("colors", "type", "radius", "surfaces"))
    tokens = theme["colors"]
    keys(tokens, TOKENS)
    for key, value in tokens.items():
        color(value, f"theme.colors.{key}")
    keys(theme["type"], ("title", "body", "small"))
    keys(theme["radius"], ("card", "panel"))
    for key, lo, hi in (("title", 16, 80), ("body", 14, 60), ("small", 12, 48)):
        number(theme["type"], key, lo, hi, float)
    for key in ("card", "panel"):
        number(theme["radius"], key, 0, 60)
    surfaces = theme["surfaces"]
    keys(surfaces, ("panel", "panelLit", "pill", "pillLit"))
    for spec in surfaces.values():
        keys(spec, ("image",))
        asset(spec["image"], "patch")

    cards = docs["cards"]
    keys(cards, ("classic",))
    classic = cards["classic"]
    card_colors = ("boxColor", "boxFocusedColor", "textFocusedColor")
    keys(classic, ("info", "focusScale", "mask", "outline", "boxHeight", *card_colors), ("base",))
    if "base" in classic:
        choice(classic["base"], ("classic",), "built-in base")
    choice(classic["info"], ("box",), "classic info mode")
    number(classic, "focusScale", 1, 1.2, float)
    number(classic, "boxHeight", 60, 200)
    for key in card_colors:
        color(classic[key], key, references=True)
    asset(classic["mask"], "mask")
    ring = asset(classic["outline"], "patch")
    check(ring.getpixel((ring.width // 2, ring.height // 2))[3] == 0
          and ring.getpixel((ring.width // 2, 2))[3] >= 245, "outline obscures or fails to mark the card")

    home = docs["home"]
    keys(home, ("feeds", "header", "rows", "grid"))
    choice(home["feeds"], ("auto",), "feed mode")
    flag(home, "header")
    rows = home["rows"]
    row_nums = {"top": (0, 900), "inset": (0, 300), "cardWidth": (160, 900), "cardGap": (0, 120),
                "rowHeight": (100, 1000)}
    keys(rows, ("underRail", "card", *row_nums))
    flag(rows, "underRail")
    check(not rows["underRail"], "shelves must start beside the drawer")
    choice(rows["card"], cards, "row card")
    for key, (lo, hi) in row_nums.items():
        number(rows, key, lo, hi)
    grid = home["grid"]
    keys(grid, ("top", "left"))
    number(grid, "top", 0, 1000)
    number(grid, "left", -1, 600)
    rail = docs["rail"]
    drawer_colors = ("panelColor", "panelOpenColor", "currentColor", "focusedColor", "focusedTextColor")
    keys(rail, ("mode", "width", "openWidth", "icons", *drawer_colors))
    choice(rail["mode"], ("drawer",), "navigation rail mode")
    number(rail, "width", 60, 300)
    number(rail, "openWidth", rail["width"], 700)
    for key in drawer_colors:
        color(rail[key], key)
        check(ImageColor.getcolor(rail[key], "RGBA")[3] == 255, f"{key}: drawer colors must be opaque")
    keys(rail["icons"], ICONS)
    for path in rail["icons"].values():
        asset(path, "icon")
    if "preview" in docs["plugin"]:
        asset(docs["plugin"]["preview"], "preview")
    check(set(files) - JSON_FILES - {LICENSE_ENTRY} == assets.keys(), "package contains unreferenced runtime images")

    def rgb(key):
        return ImageColor.getcolor(tokens[key], "RGBA")

    ratios = {}
    for fg, bg, minimum in (
        ("text", "background", 7), ("textDim", "surface", 7), ("textMuted", "surface", 7),
        ("text", "pageTint", 7), ("cardTextFocused", "cardInfoFocused", 7),
        ("textFocusedDim", "cardInfoFocused", 7), ("text", "accent", 4.5),
        ("accent", "surface", 3), ("accent", "background", 3),
    ):
        ratio = contrast(rgb(fg), rgb(bg))
        check(ratio >= minimum, f"low contrast {fg}/{bg}: {ratio:.2f}:1")
        ratios[f"{fg}/{bg}"] = ratio
    native_badge = (241, 241, 241, 255)
    white = (255, 255, 255, 255)
    for label, bg in (("LIVE", rgb("accent")), ("duration", composited((0, 0, 0, 209), white))):
        ratio = contrast(native_badge, bg)
        check(ratio >= 4.5, f"native {label} badge has low contrast: {ratio:.2f}:1")
        ratios[f"{label} badge"] = ratio
    for key, spec in surfaces.items():
        im = assets[spec["image"]]
        ratio = contrast(rgb("text"), composited(im.getpixel((im.width // 2, im.height // 2)), white))
        check(ratio >= 7, f"low contrast translucent {key} over white: {ratio:.2f}:1")
        ratios[key + "/white"] = ratio
    for label, foreground, background in (
        ("drawer at rest", rgb("icon"), rail["panelColor"]),
        ("drawer open", rgb("text"), rail["panelOpenColor"]),
        ("drawer current", rgb("text"), rail["currentColor"]),
        ("drawer focus", ImageColor.getrgb(rail["focusedTextColor"]), rail["focusedColor"]),
    ):
        ratio = contrast(foreground, ImageColor.getrgb(background))
        check(ratio >= 7, f"low contrast {label}: {ratio:.2f}:1")
        ratios[label] = ratio
    return docs, geometry(home, rail, cards), ratios


def read_tree(root):
    images = root / "images"
    candidates = [root / name for name in sorted(JSON_FILES | {"LICENSE"})]
    candidates.extend(sorted(p for p in images.rglob("*") if p.is_file() or p.is_symlink()))
    check(images.is_dir() and not images.is_symlink(), "invalid image root")
    check(all(not p.is_symlink() for p in images.rglob("*")), "symlink inside runtime images")
    files = {}
    for path in candidates:
        name = path.relative_to(root).as_posix()
        if name == "LICENSE":
            name = LICENSE_ENTRY
        check(path_ok(name) and path.is_file() and not path.is_symlink(), f"unexpected or missing path: {name}")
        limit = MAX_JSON if name in JSON_FILES else BUDGET
        check(path.stat().st_size <= limit, f"{name} exceeds file size budget")
        files[name] = path.read_bytes()
    return files


def read_zip(path):
    check(path.stat().st_size <= MAX_ZIP, "ZIP exceeds SDK limit")
    with ZipFile(path) as z:
        entries = z.infolist()
        check(0 < len(entries) <= 1000 and sum(e.file_size for e in entries) <= BUDGET,
              "ZIP has too many entries or too much unpacked data")
        seen = set()
        files = {}
        for e in entries:
            name = e.orig_filename
            mode = stat.S_IFMT(e.external_attr >> 16)
            check(path_ok(name) and name not in seen and not e.is_dir() and mode in (0, stat.S_IFREG)
                  and not e.flag_bits & 1 and e.compress_type in (ZIP_STORED, ZIP_DEFLATED),
                  f"unsafe, unsupported or repeated ZIP entry: {name!r}")
            seen.add(name)
            with z.open(e) as f:
                data = f.read(BUDGET + 1)
            check(len(data) == e.file_size and len(data) <= BUDGET, f"invalid extracted size: {name}")
            files[name] = data
        return files


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, default=ROOT)
    cli.add_argument("--zip", type=Path, dest="archive")
    args = cli.parse_args()
    try:
        files = read_zip(args.archive) if args.archive else read_tree(args.root)
        docs, shapes, ratios = validate(files)
    except (Invalid, BadZipFile, OSError, ValueError, TypeError, OverflowError, RecursionError) as exc:
        cli.exit(1, f"FAIL: {exc}\n")
    print(f"PASS  {docs['plugin']['id']} {docs['plugin']['version']} · {len(files)} entries · "
          f"{sum(map(len, files.values())):,} unpacked bytes")
    if args.archive:
        print(f"PASS  ZIP {args.archive.stat().st_size:,} bytes")
    for name, (w, h, fw, fh) in shapes.items():
        print(f"PASS  {name}: {w}×{h} → {fw}×{fh} focused")
    for label, ratio in ratios.items():
        print(f"PASS  {label}: {ratio:.2f}:1")


if __name__ == "__main__":
    main()
