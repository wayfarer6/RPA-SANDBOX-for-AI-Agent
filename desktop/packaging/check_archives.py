"""Regression checks for portable collection dependencies and atomic imports."""
from contextlib import closing
import io
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "desktop"), str(ROOT / "integrations/rpa-mcp")]
from archives import export_collection, import_collection
from collection_icons import from_file
from collection_store import (create_collection, get_collection_icon_image, list_collections,
                              set_collection_icon, set_collection_icon_image, set_member)


class CollectionArchives(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.source = self.base / "source"
        self.source.mkdir()
        self.workflow = "2026-11-29-12-00-00"
        folder = self.source / self.workflow
        folder.mkdir()
        (folder / (self.workflow + ".py")).write_text("from bank import run\n")
        (self.source / "bank.py").write_text("from vnc_login import sign_in\ndef run(): pass\n")
        (self.source / "vnc_login.py").write_text("def sign_in(): pass\n")
        (self.source / "requirements.txt").write_text("selenium==4.54.0\n")
        (self.source / ".env").write_text("DO_NOT_EXPORT=private\n")
        (self.source / "unrelated.py").write_text("# not part of this collection\n")
        create_collection(self.source, "Demo", collection_id="demo")
        set_member(self.source, "demo", self.workflow, "add")
        self.archive = self.base / "demo.zip"
        export_collection(self.source, "demo", self.archive)

    def test_transitive_helpers_and_requirements_round_trip(self):
        target = self.base / "imported"
        import_collection(target, self.archive)
        self.assertEqual((target / "bank.py").read_bytes(), (self.source / "bank.py").read_bytes())
        self.assertTrue((target / "vnc_login.py").is_file())
        self.assertTrue((target / ".collection-requirements/demo.txt").is_file())
        self.assertFalse((target / ".env").exists())
        self.assertFalse((target / "unrelated.py").exists())
        import_collection(target, self.archive)  # identical repeat import is safe
        second = self.base / "again.zip"
        export_collection(target, "demo", second)
        with ZipFile(second) as archive:
            self.assertEqual(archive.read("support/requirements.txt"), b"selenium==4.54.0\n")

    def test_dependency_conflict_rolls_back_collection_and_files(self):
        target = self.base / "conflict"
        target.mkdir()
        (target / "vnc_login.py").write_text("# preserve the existing version\n")
        with self.assertRaisesRegex(ValueError, "different dependency"):
            import_collection(target, self.archive)
        self.assertFalse((target / "bank.py").exists())
        self.assertFalse((target / self.workflow).exists())
        self.assertEqual(list_collections(target), [])
        self.assertEqual((target / "vnc_login.py").read_text(), "# preserve the existing version\n")

    def test_requirements_without_local_helpers_are_portable(self):
        script = self.source / self.workflow / (self.workflow + ".py")
        script.write_text("import selenium\n")
        export_collection(self.source, "demo", self.archive)
        target = self.base / "requirements-only"
        import_collection(target, self.archive)
        second = self.base / "requirements-again.zip"
        export_collection(target, "demo", second)
        with ZipFile(second) as archive:
            self.assertEqual(json.loads(archive.read("collection.json"))["support_files"], ["requirements.txt"])

    def test_local_package_imports_are_portable(self):
        package = self.source / "controls"
        package.mkdir()
        (package / "__init__.py").write_text("from .fields import find_field\n")
        (package / "fields.py").write_text("def find_field(): pass\n")
        (self.source / "vnc_login.py").write_text("from controls import find_field\n")
        export_collection(self.source, "demo", self.archive)
        target = self.base / "package"
        import_collection(target, self.archive)
        self.assertEqual((target / "controls/fields.py").read_bytes(), (package / "fields.py").read_bytes())

    def test_namespace_package_imports_are_portable(self):
        package = self.source / "controls"
        package.mkdir()
        (package / "fields.py").write_text("def find_field(): pass\n")
        (self.source / "vnc_login.py").write_text("from controls.fields import find_field\n")
        export_collection(self.source, "demo", self.archive)
        target = self.base / "namespace"
        import_collection(target, self.archive)
        self.assertTrue((target / "controls/fields.py").is_file())

    def test_export_cannot_overwrite_helper_or_database(self):
        for name in ("bank.py", "collections.sqlite3", "requirements.txt"):
            before = (self.source / name).read_bytes()
            with self.assertRaisesRegex(ValueError, r"\.zip"):
                export_collection(self.source, "demo", self.source / name)
            self.assertEqual((self.source / name).read_bytes(), before)

    def test_missing_recording_rolls_back_dependencies(self):
        broken = self.base / "broken.zip"
        with ZipFile(self.archive) as source, ZipFile(broken, "w") as dest:
            for name in source.namelist():
                if not name.startswith("recordings/"):
                    dest.writestr(name, source.read(name))
        target = self.base / "missing"
        with self.assertRaisesRegex(ValueError, "recording script is missing"):
            import_collection(target, broken)
        self.assertFalse((target / "bank.py").exists())
        self.assertEqual(list_collections(target), [])

    def test_support_traversal_is_rejected(self):
        broken = self.base / "traversal.zip"
        with ZipFile(self.archive) as source, ZipFile(broken, "w") as dest:
            manifest = json.loads(source.read("collection.json"))
            manifest["support_files"].append("../outside.py")
            dest.writestr("collection.json", json.dumps(manifest))
            for name in source.namelist():
                if name != "collection.json":
                    dest.writestr(name, source.read(name))
            dest.writestr("support/../outside.py", "# must never extract\n")
        with self.assertRaisesRegex(ValueError, "dependency metadata"):
            import_collection(self.base / "target", broken)
        self.assertFalse((self.base / "outside.py").exists())

    def test_symlink_dependency_is_rejected_on_export(self):
        (self.source / "bank.py").unlink()
        outside = self.base / "outside.py"
        outside.write_text("# private\n")
        (self.source / "bank.py").symlink_to(outside)
        with self.assertRaisesRegex(ValueError, "symbolic link"):
            export_collection(self.source, "demo", self.base / "unsafe.zip")

    def test_custom_icon_roundtrip_and_reset(self):
        from PIL import Image
        fixture = self.base / "example.gif"
        Image.new("RGB", (94, 61), "teal").save(fixture, save_all=True,
            append_images=[Image.new("RGB", (94, 61), "orange")])
        icon = from_file(fixture)
        with Image.open(io.BytesIO(icon)) as png:
            self.assertEqual((png.size, png.n_frames, png.getpixel((32, 32))), ((64, 64), 1, (0, 128, 128, 255)))
        set_collection_icon(self.source, "demo", "mail")
        set_collection_icon_image(self.source, "demo", icon)
        export_collection(self.source, "demo", self.archive)
        target = self.base / "target"
        import_collection(target, self.archive)
        before = list_collections(target)[0]
        self.assertEqual(before["icon"], "mail")
        self.assertTrue(before["has_custom_icon"])
        self.assertEqual(get_collection_icon_image(target, "demo"), icon)
        set_collection_icon_image(target, "demo", None)
        self.assertFalse(list_collections(target)[0].get("has_custom_icon"))
        self.assertEqual(list_collections(target)[0]["icon"], "mail")
        import_collection(target, self.archive)
        self.assertFalse(list_collections(target)[0].get("has_custom_icon"), "Reimport should preserve local icon edits.")

    def test_icon_rejects_large_malformed_and_unsupported_images(self):
        from PIL import Image
        fixture = self.base / "clipboard.png"
        Image.new("RGB", (2049, 32)).save(fixture)
        with self.assertRaisesRegex(ValueError, "2048"):
            from_file(fixture)
        fixture.write_bytes(b"<?xml version='1.0'?><svg></svg>")
        with self.assertRaisesRegex(ValueError, "PNG, JPEG, or GIF"):
            from_file(fixture)
        fixture.write_bytes(b"0" * (4 * 1024 * 1024 + 1))
        with self.assertRaisesRegex(ValueError, "4 MiB"):
            from_file(fixture)
        with self.assertRaisesRegex(ValueError, "built-in"):
            set_collection_icon(self.source, "demo", "https://example.invalid/icon.png")

        broken = self.base / "bad-icon.zip"
        with ZipFile(self.archive) as source, ZipFile(broken, "w") as dest:
            manifest = json.loads(source.read("collection.json"))
            manifest["icon_png"] = "https://example.invalid/icon.png"
            dest.writestr("collection.json", json.dumps(manifest))
            for name in source.namelist():
                if name != "collection.json":
                    dest.writestr(name, source.read(name))
        target = self.base / "bad-icon"
        with self.assertRaisesRegex(ValueError, "portable PNG"):
            import_collection(target, broken)
        self.assertEqual(list_collections(target), [])

    def test_four_column_collection_database_remains_compatible(self):
        target = self.base / "old-database"
        target.mkdir()
        with closing(sqlite3.connect(target / "collections.sqlite3")) as db, db:
            db.execute("CREATE TABLE collections (id TEXT PRIMARY KEY, title TEXT, target_app TEXT, description TEXT)")
            db.execute("INSERT INTO collections VALUES ('older', 'Original', '', '')")
        self.assertFalse(list_collections(target)[0].get("icon"))
        set_collection_icon(target, "older", "calendar")
        with closing(sqlite3.connect(target / "collections.sqlite3")) as db, db:
            db.execute("INSERT INTO collections VALUES ('legacy-new', 'Legacy insert', '', '')")
        self.assertEqual(list_collections(target, "older")[0]["icon"], "calendar")
        self.assertFalse(list_collections(target, "legacy-new")[0].get("icon"))

    def test_legacy_collection_still_imports(self):
        for name in ("juice-shop", "passkeys-eu"):
            target = self.base / name
            import_collection(target, ROOT / "desktop/collections" / (name + ".zip"))
            self.assertEqual(len(list_collections(target)), 1)


if __name__ == "__main__":
    unittest.main()
