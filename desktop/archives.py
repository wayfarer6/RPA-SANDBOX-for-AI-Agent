"""Exchange one collection with its member recording folders."""
from contextlib import closing
import ast
import filecmp
import json
from pathlib import Path
import re
import shutil
import stat
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile

from collection_icons import from_manifest, portable
from collection_store import (COLLECTION_ICONS, COLLECTION_ID, DEFAULT_ICON, WORKFLOW_ID,
                              _connect, _write_icon, _write_icon_image, get_collection_icon_image,
                              require_collection)

FORMAT = "rpa.collection.v1"
SUPPORT_FORMAT = "rpa.collection.v2"


def _support_name(name):
    if not isinstance(name, str):
        return False
    if name == "requirements.txt":
        return True
    parts = name.split("/")
    return (all(re.fullmatch(r"[A-Za-z_]\w*", p, re.ASCII) for p in parts[:-1])
            and bool(re.fullmatch(r"[A-Za-z_]\w*\.py", parts[-1], re.ASCII)))


def _support_files(root, folders):
    """Follow local Python imports without executing collection code."""
    pending = [p for folder in folders for p in folder.rglob("*.py")]
    visited, support = set(), set()
    while pending:
        script = pending.pop()
        if script in visited:
            continue
        visited.add(script)
        if script.is_symlink() or script.resolve() != script:
            raise ValueError(f"Cannot export a symbolic link: {script.name}")
        try:
            tree = ast.parse(script.read_bytes(), filename=str(script))
        except (SyntaxError, UnicodeError) as exc:
            raise ValueError(f"Cannot read Python dependencies in {script.name}: {exc}") from exc
        modules = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                modules.add(node.module.split(".")[0])
        for module in modules:
            local = root / (module + ".py")
            package = root / module
            candidates = ([local] if local.is_file() else
                          list(package.rglob("*.py")) if package.is_dir() else [])
            for path in candidates:
                name = path.relative_to(root).as_posix()
                if not _support_name(name):
                    raise ValueError(f"Unsupported local dependency path: {name}")
                if path not in support:
                    support.add(path)
                    pending.append(path)
    if (root / "requirements.txt").is_file():
        support.add(root / "requirements.txt")
    if any(p.is_symlink() or p.resolve() != p for p in support):
        raise ValueError("A collection dependency is a symbolic link.")
    return sorted(support)


def export_collection(root, identifier, destination):
    root = Path(root).resolve()
    collection = require_collection(root, identifier)
    manifest = {k: collection[k] for k in ("id", "title", "description", "target_app", "workflows")}
    if "icon" in collection:
        manifest["icon"] = collection["icon"]
    if collection.get("has_custom_icon"):
        png = get_collection_icon_image(root, identifier)
        if png:
            manifest["icon_png"] = portable(png)
    destination = Path(destination).resolve()
    if destination.suffix.casefold() != ".zip":
        raise ValueError("Save the collection as a .zip file outside its recording folders.")
    folders = [root / member for member in collection["workflows"]]
    support = {p.relative_to(root).as_posix(): p for p in _support_files(root, folders)}
    requirements = root / ".collection-requirements" / (identifier + ".txt")
    if requirements.is_file():
        if requirements.resolve() != requirements:
            raise ValueError("Collection requirements path is a symbolic link.")
        support["requirements.txt"] = requirements
    if support:
        manifest["support_files"] = sorted(support)
    if any(destination.is_relative_to(folder) for folder in folders):
        raise ValueError("Save the ZIP outside the recording folder.")
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        output = Path(temp) / "export.zip"
        with ZipFile(output, "w", ZIP_DEFLATED) as archive:
            archive.writestr("collection.json", json.dumps({"format": SUPPORT_FORMAT if support else FORMAT, **manifest}, ensure_ascii=False))
            for name, path in sorted(support.items()):
                archive.write(path, "support/" + name)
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


def import_collection(root, source, *, icon_interpreter=None):
    root = Path(root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as temp, ZipFile(source) as archive:
        stage = Path(temp)
        entries = archive.infolist()
        if len(entries) > 50000 or sum(e.file_size for e in entries) > 2 * 1024**3:
            raise ValueError("The collection exceeds the limit of 2 GiB or 50,000 entries.")
        if "collection.json" not in archive.namelist():
            raise ValueError("This ZIP is not an RPA collection. Choose a ZIP exported from RPA Sandbox.")
        if archive.getinfo("collection.json").file_size > 1024**2:
            raise ValueError("The collection manifest is too large.")
        try:
            data = json.loads(archive.read("collection.json"))
        except (ValueError, UnicodeError) as exc:
            raise ValueError("The collection manifest is damaged. Export the collection again and retry.") from exc
        if not isinstance(data, dict) or data.get("format") not in (FORMAT, SUPPORT_FORMAT):
            raise ValueError("Unsupported collection format.")
        try:
            identifier, title, app, description, members = (data[k] for k in ("id", "title", "target_app", "description", "workflows"))
        except KeyError as exc:
            raise ValueError("Required collection metadata is missing. Export the collection again and retry.") from exc
        if not (isinstance(identifier, str) and COLLECTION_ID.fullmatch(identifier)
                and isinstance(title, str) and title.strip() and len(title) <= 160
                and isinstance(app, str) and len(app) <= 200
                and isinstance(description, str) and len(description) <= 4000
                and isinstance(members, list) and all(isinstance(m, str) and WORKFLOW_ID.fullmatch(m) for m in members)
                and len(set(members)) == len(members)):
            raise ValueError("Invalid collection metadata.")
        # Unknown presets (including those added by a newer client) fall back to
        # the folder icon. A manifest value can never reference a file or URL.
        icon = data.get("icon", DEFAULT_ICON)
        if icon not in COLLECTION_ICONS:
            icon = DEFAULT_ICON
        icon_image = from_manifest(data["icon_png"], interpreter=icon_interpreter) if "icon_png" in data else None
        allowed = set(members)
        support = data.get("support_files", [])
        if (not isinstance(support, list) or not all(_support_name(n) for n in support)
                or len({n.casefold() for n in support}) != len(support)
                or (support and data["format"] != SUPPORT_FORMAT)):
            raise ValueError("Invalid collection dependency metadata.")
        seen = set()
        for entry in entries:
            name = entry.filename
            if name.casefold() in seen:
                raise ValueError("The ZIP contains duplicate entries.")
            seen.add(name.casefold())
            if name == "collection.json":
                continue
            parts = name.split("/")
            is_support = name.startswith("support/") and name[8:] in support
            if ((not is_support and (len(parts) < 3 or parts[0] != "recordings" or parts[1] not in allowed))
                    or any(p in ("", ".", "..") or p.endswith((".", " ")) or re.fullmatch(r"(?:CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])(?:\..*)?", p, re.I)
                           or any(ord(c) < 32 or c in '<>:"\\|?*' for c in p) for p in parts)
                    or stat.S_ISLNK(entry.external_attr >> 16)):
                raise ValueError("The ZIP contains an invalid path.")
            path = stage / "support" / name[8:] if is_support else stage.joinpath(*parts[1:])
            path.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(entry) as src, path.open("xb") as dst:
                shutil.copyfileobj(src, dst)
        moved = []
        try:
            for name in support:
                item = stage / "support" / name
                if not item.is_file():
                    raise ValueError(f"A collection dependency is missing from the ZIP: {name}")
            with closing(_connect(root)) as db, db:
                db.execute("BEGIN IMMEDIATE")
                existing = db.execute("SELECT title,target_app,description FROM collections WHERE id=?", (identifier,)).fetchone()
                if existing:
                    ids = [r[0] for r in db.execute("SELECT workflow FROM members WHERE collection_id=? ORDER BY rowid", (identifier,))]
                    if existing != (title, app, description) or ids != members:
                        raise ValueError("A different collection already uses this ID.")
                else:
                    db.execute("INSERT INTO collections VALUES (?,?,?,?)", (identifier, title, app, description))
                    _write_icon(db, identifier, icon)
                    if icon_image:
                        _write_icon_image(db, identifier, icon_image)
                for name in support:
                    item = stage / "support" / name
                    target = (root / ".collection-requirements" / (identifier + ".txt")
                              if name == "requirements.txt" else root / name)
                    if target.resolve() != target:
                        raise ValueError("A collection dependency path is a symbolic link.")
                    if target.exists():
                        if not target.is_file() or not filecmp.cmp(item, target, shallow=False):
                            raise ValueError(f"A different dependency already exists: {name}. Import into a separate recordings folder.")
                    else:
                        target.parent.mkdir(parents=True, exist_ok=True)
                        item.rename(target)
                        moved.append((target, item))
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
