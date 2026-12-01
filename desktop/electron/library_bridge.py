"""Local collection actions for the Electron prototype. No recording files are executed."""
from base64 import b64decode, b64encode
from contextlib import closing
import json
import os
from pathlib import Path
import sys
from uuid import uuid4

# In a staged app the engine lives alongside this isolated interpreter invocation.
_engine = Path(os.environ["RPA_ELECTRON_ENGINE"]).resolve()
sys.path.insert(0, str(_engine))
from collection_store import (COLLECTION_ICONS, _connect, create_collection, delete_collection,
                              get_collection_icon_image, list_collections, recordings_list,
                              set_collection_icon, set_collection_icon_image, set_members, update_collection)


def library_db(root):
    db = _connect(root)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS desktop_folders (
        id TEXT PRIMARY KEY, title TEXT NOT NULL COLLATE NOCASE UNIQUE
    );
    CREATE TABLE IF NOT EXISTS desktop_folder_entries (
        collection_id TEXT PRIMARY KEY REFERENCES collections(id) ON DELETE CASCADE,
        folder_id TEXT NOT NULL REFERENCES desktop_folders(id) ON DELETE CASCADE
    );
    """)
    return db


def folder_name(name):
    if not isinstance(name, str) or not (value := name.strip()) or len(value) > 80 or not value.isprintable():
        raise ValueError("Enter a folder name of up to 80 characters.")
    return value


def _desktop_module_path():
    here = Path(__file__).resolve().parent
    sys.path.insert(0, str(here if (here / "activity.py").is_file() else here.parent))


def handle(root, op, args):
    if op == "archive-import":
        _desktop_module_path()
        from archives import import_collection
        return import_collection(root, args["file"])
    if op == "archive-export":
        _desktop_module_path()
        from archives import export_collection
        export_collection(root, args["id"], args["file"])
        return True
    if op == "history":
        module = Path(__file__).resolve().parent
        sys.path.insert(0, str(module if (module / "activity.py").is_file() else module.parent))
        from activity import history
        return [{**item, "time": item["time"].isoformat()}
                for item in history([{"path": str(root), "recordings": str(root)}])]
    if op == "catalog":
        with closing(library_db(root)) as db:
            folders = [{"id": i, "title": title, "count": count} for i, title, count in db.execute("""
                SELECT f.id,f.title,COUNT(e.collection_id) FROM desktop_folders f
                LEFT JOIN desktop_folder_entries e ON e.folder_id=f.id GROUP BY f.id,f.title ORDER BY f.title
            """)]
            folders_by_collection = dict(db.execute("SELECT collection_id,folder_id FROM desktop_folder_entries"))
        result = []
        for item in list_collections(root):
            item["folder_id"] = folders_by_collection.get(item["id"])
            if item.get("has_custom_icon"):
                raw = get_collection_icon_image(root, item["id"])
                if raw:
                    item["icon_data"] = b64encode(raw).decode("ascii")
            result.append(item)
        return {"folders": folders, "collections": result, "icons": COLLECTION_ICONS}
    if op == "recordings":
        return recordings_list(root)
    if op in ("new-folder", "rename-folder", "delete-folder", "move-collection"):
        with closing(library_db(root)) as db, db:
            if op == "new-folder":
                db.execute("INSERT INTO desktop_folders VALUES (?,?)", (uuid4().hex, folder_name(args["title"])))
            elif op == "rename-folder":
                if not db.execute("UPDATE desktop_folders SET title=? WHERE id=?", (folder_name(args["title"]), args["id"])).rowcount:
                    raise ValueError("Folder not found.")
            elif op == "delete-folder":
                if not db.execute("DELETE FROM desktop_folders WHERE id=?", (args["id"],)).rowcount:
                    raise ValueError("Folder not found.")
            elif args["folder_id"]:
                db.execute("INSERT INTO desktop_folder_entries VALUES (?,?) ON CONFLICT(collection_id) DO UPDATE SET folder_id=excluded.folder_id",
                           (args["id"], args["folder_id"]))
            else:
                db.execute("DELETE FROM desktop_folder_entries WHERE collection_id=?", (args["id"],))
        return True
    if op == "new-collection":
        return create_collection(root, args["title"], args["target"], args["description"])
    if op == "edit-collection":
        return update_collection(root, args["id"], args["title"], args["target"], args["description"])
    if op == "delete-collection":
        return delete_collection(root, args["id"])
    if op == "icon":
        return set_collection_icon(root, args["id"], args["icon"])
    if op == "icon-image":
        return set_collection_icon_image(root, args["id"], b64decode(args["png"], validate=True) if args.get("png") else None)
    if op in ("add-members", "remove-members"):
        return set_members(root, args["id"], args["workflows"], "add" if op == "add-members" else "remove")
    raise ValueError("Unknown library action.")


def main():
    import sqlite3
    root = Path(sys.argv[1]).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Choose an existing recording folder.")
    raw = sys.stdin.buffer.read(256 * 1024 + 1)
    try:
        if len(raw) > 256 * 1024:
            raise ValueError("This request is too large.")
        request = json.loads(raw)
        result = handle(root, request["op"], request["args"])
        print(json.dumps({"result": result}, ensure_ascii=True))
    except sqlite3.IntegrityError:
        print(json.dumps({"error": "That name already exists or the selected item is no longer available."}))
    except (TypeError, ValueError, KeyError, OSError) as exc:
        print(json.dumps({"error": str(exc)}))


if __name__ == "__main__":
    main()
