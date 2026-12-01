"""Collections are memberships in a recording directory. Removing one never deletes a recording."""

from contextlib import closing
from pathlib import Path
import json
import re
import sqlite3
from uuid import uuid4

WORKFLOW_ID = re.compile(r"\d{4}(?:-\d{2}){5}")
COLLECTION_ID = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")
COLLECTION_ICONS = ("folder", "document", "spreadsheet", "mail", "calendar", "browser", "automation", "juice", "bank")
DEFAULT_ICON = COLLECTION_ICONS[0]
MAX_COLLECTION_ICON_BYTES = 64 * 1024


def _connect(root):
    db = sqlite3.connect(Path(root) / "collections.sqlite3", timeout=10)
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript("""
        CREATE TABLE IF NOT EXISTS collections (
            id TEXT PRIMARY KEY, title TEXT NOT NULL, target_app TEXT NOT NULL,
            description TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS members (
            collection_id TEXT NOT NULL REFERENCES collections(id) ON DELETE CASCADE,
            workflow TEXT NOT NULL,
            PRIMARY KEY (collection_id, workflow)
        );
        CREATE TABLE IF NOT EXISTS collection_icons (
            collection_id TEXT PRIMARY KEY REFERENCES collections(id) ON DELETE CASCADE,
            icon TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS collection_icon_images (
            collection_id TEXT PRIMARY KEY REFERENCES collections(id) ON DELETE CASCADE,
            png BLOB NOT NULL CHECK (length(png) BETWEEN 1 AND 65536)
        );
    """)
    return db


def _recording(root, workflow):
    if not isinstance(workflow, str) or not WORKFLOW_ID.fullmatch(workflow):
        raise ValueError("Select a timestamped recording ID.")
    root = Path(root).resolve()
    script = root / workflow / f"{workflow}.py"
    return script.is_file() and script.resolve() == script


def workflow_details(root, workflow):
    """Read display information without importing or executing the recording."""
    folder = Path(root).resolve() / workflow
    robot = folder / f"{workflow}.robot"
    details = {"workflow": workflow}
    meta = folder / "meta.json"
    try:
        if meta.resolve() == meta:
            data = json.loads(meta.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                details.update({key: data[key] for key in ("title", "description", "target_app")
                                if isinstance(data.get(key), str) and data[key].strip()})
    except (OSError, ValueError):
        pass
    if robot.resolve() == robot and robot.is_file():
        details["robot_path"] = f"{workflow}/{workflow}.robot"
        try:
            in_settings = False
            for line in robot.read_text(encoding="utf-8-sig").splitlines():
                if line.lstrip().startswith("***"):
                    in_settings = line.strip().strip("* ").casefold() == "settings"
                if not in_settings:
                    continue
                fields = re.split(r" {2,}|\t+", line.strip(), maxsplit=2)
                if len(fields) == 3 and fields[0].casefold() == "metadata":
                    key = {"title": "title", "description": "description", "target app": "target_app"}.get(
                        fields[1].casefold())
                    if key and fields[2]:
                        details[key] = re.sub(r"\\(.)", lambda match: {
                            "n": "\n", "r": "\r", "t": "\t",
                        }.get(match[1], match[1]), fields[2])
        except (OSError, UnicodeError):
            pass
    details.setdefault("title", workflow)
    return details


def list_collections(root, collection_id=None):
    if not (Path(root) / "collections.sqlite3").exists():
        return []
    with closing(_connect(root)) as db:
        rows = db.execute("""
            SELECT id, title, target_app, description, icon,
                collection_icon_images.collection_id IS NOT NULL FROM collections
            LEFT JOIN collection_icons ON collection_icons.collection_id = collections.id
            LEFT JOIN collection_icon_images ON collection_icon_images.collection_id = collections.id
            ORDER BY title, id
        """)
        result = []
        for identifier, title, target_app, description, icon, has_custom_icon in rows:
            if collection_id and collection_id != identifier:
                continue
            workflows = [name for (name,) in db.execute(
                "SELECT workflow FROM members WHERE collection_id = ? ORDER BY rowid", (identifier,)
            ) if _recording(root, name)]
            item = {"id": identifier, "title": title, "target_app": target_app,
                    "description": description, "workflows": workflows,
                    "recordings": [workflow_details(root, name) for name in workflows]}
            if icon in COLLECTION_ICONS and icon != DEFAULT_ICON:
                item["icon"] = icon
            if has_custom_icon:
                item["has_custom_icon"] = True
            result.append(item)
        return result


def _collection_text(title, target_app, description):
    if not isinstance(title, str) or not title.strip() or len(title) > 160:
        raise ValueError("Collection title must be between 1 and 160 characters.")
    if (not isinstance(target_app, str) or len(target_app) > 200
            or not isinstance(description, str) or len(description) > 4000):
        raise ValueError("Collection application and description must be valid text.")
    return title.strip(), target_app.strip(), description.strip()


def create_collection(root, title, target_app="", description="", collection_id=None):
    metadata = _collection_text(title, target_app, description)
    identifier = collection_id or uuid4().hex
    if not isinstance(identifier, str) or not COLLECTION_ID.fullmatch(identifier):
        raise ValueError("Invalid collection ID.")
    try:
        with closing(_connect(root)) as db, db:
            db.execute("INSERT INTO collections VALUES (?, ?, ?, ?)",
                       (identifier, *metadata))
    except sqlite3.IntegrityError as exc:
        raise ValueError("A collection with that ID already exists.") from exc
    return list_collections(root, identifier)[0]


def require_collection(root, collection_id):
    if not isinstance(collection_id, str) or not COLLECTION_ID.fullmatch(collection_id):
        raise ValueError("Select a valid collection.")
    collections = list_collections(root, collection_id)
    if not collections:
        raise ValueError("Collection not found.")
    return collections[0]


def update_collection(root, collection_id, title, target_app="", description=""):
    """Edit metadata without replacing the collection, its membership or its icons."""
    if not isinstance(collection_id, str) or not COLLECTION_ID.fullmatch(collection_id):
        raise ValueError("Select a valid collection.")
    metadata = _collection_text(title, target_app, description)
    with closing(_connect(root)) as db, db:
        if not db.execute("UPDATE collections SET title=?, target_app=?, description=? WHERE id=?",
                          (*metadata, collection_id)).rowcount:
            raise ValueError("Collection not found.")


def delete_collection(root, collection_id):
    """Delete the collection and its database metadata, not recording or support files."""
    if not isinstance(collection_id, str) or not COLLECTION_ID.fullmatch(collection_id):
        raise ValueError("Select a valid collection.")
    with closing(_connect(root)) as db, db:
        if not db.execute("DELETE FROM collections WHERE id=?", (collection_id,)).rowcount:
            raise ValueError("Collection not found.")


def recordings_list(root):
    directory = Path(root)
    if not directory.is_dir():
        return []
    return [workflow_details(directory, entry.name) for entry in sorted(directory.iterdir(), reverse=True)
            if WORKFLOW_ID.fullmatch(entry.name) and _recording(directory, entry.name)]


def _write_icon(db, collection_id, icon):
    if icon not in COLLECTION_ICONS:
        raise ValueError("Choose a built-in collection icon.")
    if icon == DEFAULT_ICON:
        db.execute("DELETE FROM collection_icons WHERE collection_id = ?", (collection_id,))
    else:
        db.execute("INSERT OR REPLACE INTO collection_icons VALUES (?, ?)", (collection_id, icon))


def set_collection_icon(root, collection_id, icon):
    require_collection(root, collection_id)
    with closing(_connect(root)) as db, db:
        _write_icon(db, collection_id, icon)
    return require_collection(root, collection_id)


def _write_icon_image(db, collection_id, png):
    if png is None:
        db.execute("DELETE FROM collection_icon_images WHERE collection_id = ?", (collection_id,))
        return
    if (not isinstance(png, bytes) or not png.startswith(b"\x89PNG\r\n\x1a\n")
            or len(png) > MAX_COLLECTION_ICON_BYTES):
        raise ValueError("A custom collection icon must be a small PNG.")
    db.execute("INSERT OR REPLACE INTO collection_icon_images VALUES (?, ?)", (collection_id, png))


def get_collection_icon_image(root, collection_id):
    with closing(_connect(root)) as db:
        row = db.execute("SELECT png FROM collection_icon_images WHERE collection_id = ?", (collection_id,)).fetchone()
        return row[0] if row else None


def set_collection_icon_image(root, collection_id, png):
    require_collection(root, collection_id)
    with closing(_connect(root)) as db, db:
        _write_icon_image(db, collection_id, png)
    return require_collection(root, collection_id)


def set_members(root, collection_id, workflows, action):
    """Apply a selection together or leave every membership unchanged on error."""
    if not isinstance(collection_id, str) or not COLLECTION_ID.fullmatch(collection_id):
        raise ValueError("Select a valid collection.")
    if action not in ("add", "remove"):
        raise ValueError("Choose add or remove.")
    workflows = tuple(workflows)
    for workflow in workflows:
        if not isinstance(workflow, str) or not WORKFLOW_ID.fullmatch(workflow):
            raise ValueError("Select a timestamped recording ID.")
        if action == "add" and not _recording(root, workflow):
            raise ValueError("Recording not found in this recordings folder.")
    sql = ("INSERT OR IGNORE INTO members VALUES (?, ?)" if action == "add" else
           "DELETE FROM members WHERE collection_id = ? AND workflow = ?")
    with closing(_connect(root)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        if not db.execute("SELECT 1 FROM collections WHERE id=?", (collection_id,)).fetchone():
            raise ValueError("Collection not found.")
        db.executemany(sql, ((collection_id, workflow) for workflow in workflows))


def set_member(root, collection_id, workflow, action):
    set_members(root, collection_id, (workflow,), action)
    return require_collection(root, collection_id)


def main():
    import sys

    root, action, *args = sys.argv[1:]
    if action == "list":
        result = list_collections(root)
    elif action == "recordings":
        result = recordings_list(root)
    elif action == "create":
        result = create_collection(root, *args)
    else:
        result = set_member(root, *args, action)
    print(json.dumps(result))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, sqlite3.Error) as exc:
        raise SystemExit(str(exc)) from exc
