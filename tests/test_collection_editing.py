from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from zipfile import ZipFile
import json

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "integrations/rpa-mcp"))
from collection_store import (create_collection, delete_collection, get_collection_icon_image,
                              recordings_list, require_collection, set_collection_icon,
                              set_collection_icon_image, set_members, update_collection)


class CollectionEditing(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.workflows = ("2026-12-01-13-30-01", "2026-12-01-13-30-02")
        for identifier in self.workflows:
            (self.root / identifier).mkdir()
            (self.root / identifier / (identifier + ".py")).write_text("# Saved recording\n")
        create_collection(self.root, "Example One", collection_id="one")
        create_collection(self.root, "Example Two", collection_id="two")

    def test_edit_preserves_membership_id_and_both_icon_slots(self):
        set_members(self.root, "one", self.workflows, "add")
        set_collection_icon(self.root, "one", "bank")
        png_metadata_row = b"\x89PNG\r\n\x1a\n" + b"fixture"
        set_collection_icon_image(self.root, "one", png_metadata_row)
        update_collection(self.root, "one", " Updated ", " Demo ", " One\nTwo ")
        collection = require_collection(self.root, "one")
        self.assertEqual((collection["title"], collection["target_app"], collection["description"]),
                         ("Updated", "Demo", "One\nTwo"))
        self.assertEqual(collection["workflows"], list(self.workflows))
        self.assertEqual(collection["icon"], "bank")
        self.assertEqual(get_collection_icon_image(self.root, "one"), png_metadata_row)
        with self.assertRaises(ValueError):
            update_collection(self.root, "one", "")
        self.assertEqual(require_collection(self.root, "one")["title"], "Updated")

    def test_batch_is_atomic_and_removal_never_deletes_recordings(self):
        with self.assertRaisesRegex(ValueError, "Recording not found"):
            set_members(self.root, "one", (*self.workflows, "2020-01-01-00-00-00"), "add")
        self.assertEqual(require_collection(self.root, "one")["workflows"], [])
        self.assertEqual([item["workflow"] for item in recordings_list(self.root)], list(reversed(self.workflows)))
        set_members(self.root, "one", self.workflows, "add")
        set_members(self.root, "two", self.workflows, "add")
        set_members(self.root, "one", self.workflows[:1], "remove")
        self.assertEqual(require_collection(self.root, "one")["workflows"], list(self.workflows[1:]))
        set_collection_icon(self.root, "one", "juice")
        delete_collection(self.root, "one")
        with self.assertRaisesRegex(ValueError, "Collection not found"):
            require_collection(self.root, "one")
        self.assertEqual(require_collection(self.root, "two")["workflows"], list(self.workflows))
        self.assertEqual(len(recordings_list(self.root)), 2)
        with sqlite3.connect(self.root / "collections.sqlite3") as db:
            for table in ("members", "collection_icons", "collection_icon_images"):
                self.assertIsNone(db.execute(f"SELECT 1 FROM {table} WHERE collection_id='one'").fetchone())

    def test_bundled_and_repository_examples_keep_topic_icons(self):
        with ZipFile(REPO / "desktop/collections/juice-shop.zip") as collection:
            self.assertEqual(json.loads(collection.read("collection.json"))["icon"], "juice")
        self.assertEqual(require_collection(REPO / "examples/juice-shop", "juice-shop")["icon"], "juice")
        for directory, identifier in (("altoroj", "altoroj-banking"),
                                      ("gildong-bank/recordings/rpa-bank", "rpa-bank-demo")):
            self.assertEqual(require_collection(REPO / "examples" / directory, identifier)["icon"], "bank")
