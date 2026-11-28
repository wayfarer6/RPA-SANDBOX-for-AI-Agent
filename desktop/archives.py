"""Exchange one collection with its member recording folders."""
from contextlib import closing
import filecmp
import json
from pathlib import Path
import re
import shutil
import stat
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile

from collection_store import COLLECTION_ID, WORKFLOW_ID, _connect, require_collection

FORMAT = "rpa.collection.v1"


def export_collection(root, identifier, destination):
    collection = require_collection(root, identifier)
    manifest = {k: collection[k] for k in ("id", "title", "description", "target_app", "workflows")}
    destination = Path(destination).resolve()
    folders = [Path(root).resolve() / member for member in collection["workflows"]]
    if any(destination.is_relative_to(folder) for folder in folders):
        raise ValueError("Save the ZIP outside the recording folder.")
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        output = Path(temp) / "export.zip"
        with ZipFile(output, "w", ZIP_DEFLATED) as archive:
            archive.writestr("collection.json", json.dumps({"format": FORMAT, **manifest}, ensure_ascii=False))
            for folder in folders:
                for path in sorted(folder.rglob("*")):
                    if path.is_symlink():
                        raise ValueError(f"Cannot export a symbolic link: {path.name}")
                    if path.is_file():
                        archive.write(path, "recordings/" + path.relative_to(folder.parent).as_posix())
        output.replace(destination)


def _files(folder):
    paths = list(folder.rglob("*"))
    if any(p.is_symlink() for p in paths):
        raise ValueError("The recording folder contains a symbolic link.")
    return {p.relative_to(folder) for p in paths if p.is_file()}


def _same_recording(left, right):
    files = _files(left)
    return files == _files(right) and all(filecmp.cmp(left / f, right / f, shallow=False) for f in files)


def import_collection(root, source):
    root = Path(root).resolve()
    with tempfile.TemporaryDirectory(dir=root) as temp, ZipFile(source) as archive:
        stage = Path(temp)
        entries = archive.infolist()
        if len(entries) > 50000 or sum(e.file_size for e in entries) > 2 * 1024**3:
            raise ValueError("The collection exceeds the limit of 2 GiB or 50,000 entries.")
        if archive.getinfo("collection.json").file_size > 1024**2:
            raise ValueError("The collection manifest is too large.")
        data = json.loads(archive.read("collection.json"))
        if not isinstance(data, dict) or data.get("format") != FORMAT:
            raise ValueError("Unsupported collection format.")
        identifier, title, app, description, members = (data[k] for k in ("id", "title", "target_app", "description", "workflows"))
        if not (isinstance(identifier, str) and COLLECTION_ID.fullmatch(identifier)
                and isinstance(title, str) and title.strip() and len(title) <= 160
                and isinstance(app, str) and len(app) <= 200
                and isinstance(description, str) and len(description) <= 4000
                and isinstance(members, list) and all(isinstance(m, str) and WORKFLOW_ID.fullmatch(m) for m in members)
                and len(set(members)) == len(members)):
            raise ValueError("Invalid collection metadata.")
        allowed = set(members)
        seen = set()
        for entry in entries:
            name = entry.filename
            if name.casefold() in seen:
                raise ValueError("The ZIP contains duplicate entries.")
            seen.add(name.casefold())
            if name == "collection.json":
                continue
            parts = name.split("/")
            if (len(parts) < 3 or parts[0] != "recordings" or parts[1] not in allowed
                    or any(p in ("", ".", "..") or p.endswith((".", " ")) or re.fullmatch(r"(?:CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])(?:\..*)?", p, re.I)
                           or any(ord(c) < 32 or c in '<>:"\\|?*' for c in p) for p in parts)
                    or stat.S_ISLNK(entry.external_attr >> 16)):
                raise ValueError("The ZIP contains an invalid path.")
            path = stage.joinpath(*parts[1:])
            path.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(entry) as src, path.open("xb") as dst:
                shutil.copyfileobj(src, dst)
        moved = []
        try:
            with closing(_connect(root)) as db, db:
                db.execute("BEGIN IMMEDIATE")
                existing = db.execute("SELECT title,target_app,description FROM collections WHERE id=?", (identifier,)).fetchone()
                if existing:
                    ids = [r[0] for r in db.execute("SELECT workflow FROM members WHERE collection_id=? ORDER BY rowid", (identifier,))]
                    if existing != (title, app, description) or ids != members:
                        raise ValueError("A different collection already uses this ID.")
                else:
                    db.execute("INSERT INTO collections VALUES (?,?,?,?)", (identifier, title, app, description))
                for member in members:
                    folder = stage / member
                    if not (folder / (member + ".py")).is_file():
                        raise ValueError("A recording script is missing from the ZIP.")
                    target = root / member
                    if target.is_symlink():
                        raise ValueError("The recording path is a symbolic link.")
                    if target.exists():
                        if not target.is_dir() or not _same_recording(folder, target):
                            raise ValueError(f"A different recording already uses this ID: {member}")
                    else:
                        folder.rename(target)
                        moved.append((target, folder))
                    db.execute("INSERT OR IGNORE INTO members VALUES (?,?)", (identifier, member))
        except BaseException:
            for target, folder in reversed(moved):
                target.rename(folder)
            raise
    return title
