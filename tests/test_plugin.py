"""Independent inputs for the package, asset and geometry checks."""
import io
import json
import stat
import sys
import tempfile
import unittest
import warnings
from pathlib import Path
from zipfile import ZipFile, ZipInfo

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from generate_assets import generate
from package_plugin import package
from validate_plugin import Invalid, read_tree, read_zip, validate


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.files = read_tree(ROOT)

    def mutate(self, name, change):
        doc = json.loads(self.files[name])
        change(doc)
        self.files[name] = json.dumps(doc).encode()

    def test_runtime_geometry_and_contrast(self):
        _, geometry, ratios = validate(self.files)
        self.assertEqual(geometry["shelf"], (520, 398, 543.4, 415.9))
        self.assertEqual(geometry["grid"], (403, 332, 421.1, 346.9))
        self.assertGreater(ratios["drawer open"], 10)
        self.assertGreater(ratios["pillLit/white"], 8)

    def test_wrong_sdk(self):
        self.mutate("plugin.json", lambda d: d.update(sdk="1.1"))
        with self.assertRaisesRegex(Invalid, "SDK 1.0"):
            validate(self.files)

    def test_duplicate_key(self):
        self.files["plugin.json"] = self.files["plugin.json"].replace(b'"sdk":', b'"sdk": "1.0", "sdk":')
        with self.assertRaisesRegex(Invalid, "duplicate"):
            validate(self.files)

    def test_unknown_card_option(self):
        self.mutate("cards.json", lambda d: d["classic"].update(blurRadius=9))
        with self.assertRaisesRegex(Invalid, "blurRadius"):
            validate(self.files)

    def test_wrong_numeric_type_and_overflow(self):
        for bad in (True, 1.21, "1.06"):
            with self.subTest(value=bad):
                self.mutate("cards.json", lambda d: d["classic"].update(focusScale=bad))
                with self.assertRaisesRegex(Invalid, "focusScale"):
                    validate(self.files)

    def test_invalid_drawer_color(self):
        self.mutate("rail.json", lambda d: d.update(panelOpenColor="periwinkle"))
        with self.assertRaisesRegex(Invalid, "color or token"):
            validate(self.files)
        self.mutate("rail.json", lambda d: d.update(panelOpenColor="#322B2580"))
        with self.assertRaisesRegex(Invalid, "must be opaque"):
            validate(self.files)

    def test_missing_or_orphaned_assets(self):
        path = "images/thumbnail-mask.png"
        data = self.files.pop(path)
        with self.assertRaisesRegex(Invalid, "missing"):
            validate(self.files)
        self.files[path] = data
        self.files["images/unused.png"] = data
        with self.assertRaisesRegex(Invalid, "unreferenced"):
            validate(self.files)

    def test_broken_patch(self):
        path = "images/pill-lit.9.png"
        with Image.open(io.BytesIO(self.files[path])) as image:
            tile = image.copy()
        tile.putpixel((0, 0), (0, 0, 0, 255))
        out = io.BytesIO()
        tile.save(out, format="PNG")
        self.files[path] = out.getvalue()
        with self.assertRaisesRegex(Invalid, "corners"):
            validate(self.files)

    def test_rejects_custom_base_and_missing_look(self):
        self.mutate("cards.json", lambda d: d["classic"].update(base="original"))
        with self.assertRaisesRegex(Invalid, "built-in base"):
            validate(self.files)
        self.files["cards.json"] = read_tree(ROOT)["cards.json"]
        self.mutate("home.json", lambda d: d["rows"].update(card="original"))
        with self.assertRaisesRegex(Invalid, "row card"):
            validate(self.files)

    def test_geometry_rejects_neighbor_overlap(self):
        self.mutate("home.json", lambda d: d["rows"].update(cardGap=6))
        with self.assertRaisesRegex(Invalid, "collides"):
            validate(self.files)

    def test_shelves_cannot_overlap_drawer_or_restore_hero(self):
        self.mutate("home.json", lambda d: d["rows"].update(underRail=True))
        with self.assertRaisesRegex(Invalid, "beside the drawer"):
            validate(self.files)
        self.files["home.json"] = read_tree(ROOT)["home.json"]
        self.mutate("home.json", lambda d: d.update(hero={}))
        with self.assertRaisesRegex(Invalid, "unknown keys.*hero"):
            validate(self.files)

    def test_insufficient_contrast(self):
        self.mutate("theme.json", lambda d: d["colors"].update(text="#383F50"))
        with self.assertRaisesRegex(Invalid, "low contrast"):
            validate(self.files)

    def test_unsafe_and_duplicate_zip_members(self):
        for bad in ("../theme.json", "/theme.json", "images/../../x.png", "images/icon.exe",
                    "images//foo.png", "images\\abc.png", "plugin.json", ".github/workflows/check.yml"):
            with self.subTest(path=bad), tempfile.TemporaryDirectory() as temp:
                path = Path(temp) / "test.zip"
                with ZipFile(path, "w") as archive:
                    archive.writestr("plugin.json", b"{}")
                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore", category=UserWarning)
                        archive.writestr(bad, b"{}")
                with self.assertRaisesRegex(Invalid, "ZIP entry"):
                    read_zip(path)

    def test_symlink_member(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "test.zip"
            with ZipFile(path, "w") as archive:
                info = ZipInfo("images/link.png")
                info.create_system = 3
                info.external_attr = (stat.S_IFLNK | 0o777) << 16
                archive.writestr(info, "../etc")
            with self.assertRaisesRegex(Invalid, "ZIP entry"):
                read_zip(path)

    def test_archive_payload_budget(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "test.zip"
            with ZipFile(path, "w") as archive:
                archive.writestr("images/huge.png", b"A" * (161 << 10))
            with self.assertRaisesRegex(Invalid, "unpacked"):
                read_zip(path)

    def test_reproducible_art_and_package(self):
        with tempfile.TemporaryDirectory() as temp:
            fixture = Path(temp)
            generate(fixture)
            actual = {p.relative_to(fixture).as_posix(): p.read_bytes() for p in fixture.rglob("*.png")}
            expected = {name: data for name, data in self.files.items() if name.endswith(".png")}
            self.assertEqual(actual, expected)
            left = fixture / "left" / "plugin.zip"
            right = fixture / "right" / "plugin.zip"
            self.assertEqual(package(ROOT, left), package(ROOT, right))
            self.assertEqual(left.read_bytes(), right.read_bytes())
            self.assertEqual(read_zip(left), self.files)
            self.assertEqual(left.with_suffix(".zip.sha256").read_bytes(), right.with_suffix(".zip.sha256").read_bytes())


if __name__ == "__main__":
    unittest.main()
