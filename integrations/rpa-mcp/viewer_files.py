"""Bounded file exchange with one running sandbox's mounted desktop home."""
import base64
import binascii
from contextlib import ExitStack, contextmanager, nullcontext
import errno
import hmac
import io
import json
import os
import stat
import tempfile
import time
from unicodedata import category
from urllib.parse import quote, unquote

from sandbox_runtime import GRAPHICS_MODES
from shared_worker import locked

NAME = "RPA Exchange"
MAX_FILES = 64
CHUNK = 65536
# Keep in-band agent requests and responses small; browser transfers still stream.
MCP_MAX_FILE_BYTES = 64 * 1024
MCP_MAX_DATA_CHARS = 4 * ((MCP_MAX_FILE_BYTES + 2) // 3)


class Rejected(ValueError):
    def __init__(self, status, message):
        self.status = status
        super().__init__(message)


def filename(encoded):
    try:
        name = unquote(encoded, errors="strict")
        length = len(name.encode("utf-8"))
    except UnicodeError as exc:
        raise Rejected(400, "Invalid file name.") from exc
    if (not name or length > 180 or name.startswith(".") or name != name.strip()
            or any(category(c)[0] == "C" or c in '/\\:*?"<>|' for c in name)):
        raise Rejected(400, "Invalid file name.")
    return name


@contextmanager
def exchange(workspace, *, create=False):
    """Walk trusted mount components without following links, including the guest folder."""
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    with ExitStack() as stack:
        def folder(part, parent=None):
            fd = os.open(part, flags, dir_fd=parent)
            stack.callback(os.close, fd)
            return fd

        base = folder(workspace)
        config = folder("config", base)
        fd = os.open("sandbox.json", os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=config)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size > CHUNK:
                raise Rejected(403, "Invalid sandbox state.")
            state = json.load(stream)
        if (state.get("status") != "running" or state.get("engine") not in ("docker", "podman")
                or state.get("mode") not in GRAPHICS_MODES):
            raise Rejected(403, "File exchange requires a running managed sandbox.")
        home = base
        for part in ("sandbox", "volumes", state["engine"], state["mode"], "home"):
            home = folder(part, home)
        if create:
            try:
                os.mkdir(NAME, 0o700, dir_fd=home)
            except FileExistsError:
                pass
        try:
            directory = folder(NAME, home)
        except FileNotFoundError:
            directory = None
        yield directory


def inventory(directory):
    files, count = [], 0
    if directory is None:
        return files, count
    with os.scandir(directory) as entries:
        for index, entry in enumerate(entries):
            if index >= MAX_FILES:
                raise Rejected(409, "Exchange folder contains too many entries.")
            count += 1
            try:
                info = entry.stat(follow_symlinks=False)
            except FileNotFoundError:
                continue
            try:
                valid = filename(entry.name.replace("%", "%25")) == entry.name
            except Rejected:
                valid = False
            if valid and stat.S_ISREG(info.st_mode) and info.st_nlink == 1:
                files.append({"name": entry.name, "size": info.st_size})
    return sorted(files, key=lambda f: f["name"].casefold()), count


def list_files(workspace):
    with exchange(workspace) as directory:
        return inventory(directory)[0]


@contextmanager
def download(workspace, name):
    with exchange(workspace) as directory:
        if directory is None:
            raise Rejected(404, "File not found.")
        entry = os.stat(name, dir_fd=directory, follow_symlinks=False)
        if not stat.S_ISREG(entry.st_mode) or entry.st_nlink != 1:
            raise Rejected(404, "File not found.")
        fd = os.open(name, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=directory)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(stream.fileno())
            if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                    or (info.st_dev, info.st_ino) != (entry.st_dev, entry.st_ino)):
                raise Rejected(404, "File not found.")
            yield stream, info.st_size


def browser_download(headers, query, csrf):
    """Permit a normal browser download only from the authenticated same-origin page."""
    return (headers.get("Sec-Fetch-Site") == "same-origin"
            and hmac.compare_digest(query.encode(), b"download=" + csrf))


def send_attachment(handler, name, stream, size, current):
    """Stream a fixed-length attachment without materializing it in memory."""
    current()
    handler.connection.settimeout(30)
    handler.send_response(200)
    handler.send_header("Content-Type", "application/octet-stream")
    handler.send_header("Content-Length", str(size))
    handler.send_header("Content-Disposition", "attachment; filename*=UTF-8''" + quote(name, safe=""))
    handler.send_header("X-Content-Type-Options", "nosniff")
    handler.send_header("Cache-Control", "no-store")
    handler.send_header("Referrer-Policy", "no-referrer")
    handler.end_headers()
    remaining, check_at = size, time.monotonic() + 0.5
    try:
        while remaining:
            if time.monotonic() >= check_at:
                current()
                check_at = time.monotonic() + 0.5
            block = stream.read(min(remaining, CHUNK))
            if not block:
                break
            handler.wfile.write(block)
            remaining -= len(block)
    except (OSError, ValueError, RuntimeError):
        # Headers already went out; close instead of appending an error to the file.
        handler.close_connection = True


def write_chunk(stream, block):
    try:
        stream.write(block)
    except OSError as exc:
        if exc.errno in (errno.ENOSPC, errno.EDQUOT):
            raise Rejected(507, "The sandbox disk is full or the disk quota was reached.") from exc
        raise


def upload(workspace, name, length, stream, finish, current):
    """Stage privately, then publish atomically without overwriting."""
    with tempfile.NamedTemporaryFile(dir=workspace / "config", prefix=".exchange-") as scratch:
        current()
        remaining, check_at = length, time.monotonic() + 0.5
        while remaining:
            if time.monotonic() >= check_at:
                current()
                check_at = time.monotonic() + 0.5
            block = stream.read1(min(remaining, CHUNK))
            if not block:
                raise Rejected(400, "Incomplete upload.")
            write_chunk(scratch, block)
            remaining -= len(block)
        try:
            scratch.flush()
        except OSError as exc:
            if exc.errno in (errno.ENOSPC, errno.EDQUOT):
                raise Rejected(507, "The sandbox disk is full or the disk quota was reached.") from exc
            raise
        with locked(workspace / "config" / "sandbox-operation.lock"), finish():
            with exchange(workspace, create=True) as directory:
                _, count = inventory(directory)
                if count >= MAX_FILES:
                    raise Rejected(409, "Exchange folder is full.")
                try:
                    os.link(scratch.name, name, dst_dir_fd=directory, follow_symlinks=False)
                except FileExistsError as exc:
                    raise Rejected(409, "A file with this name already exists.") from exc


def mcp_files(workspace, args):
    """Use the same exchange directory as noVNC without passing URLs or paths."""
    operation = args.get("action")
    if operation == "list" and args.keys() == {"action"}:
        return {"files": list_files(workspace), "max_transfer_bytes": MCP_MAX_FILE_BYTES}
    if operation not in ("upload", "download"):
        raise ValueError("Use list, upload, or download with the documented arguments.")
    required = {"action", "name", "data"} if operation == "upload" else {"action", "name"}
    if not required <= args.keys() <= required | {"encoding"}:
        raise ValueError("Arguments do not match the file operation.")
    name = args.get("name")
    if not isinstance(name, str) or len(name) > 180:
        raise ValueError("Invalid file name.")
    # MCP takes a literal filename; preserve percent signs just as inventory does.
    name = filename(name.replace("%", "%25"))
    encoding = args.get("encoding", "utf-8")
    if encoding not in ("utf-8", "base64"):
        raise ValueError("Choose utf-8 or base64.")
    if operation == "upload":
        data = args["data"]
        if not isinstance(data, str) or len(data) > MCP_MAX_DATA_CHARS:
            raise ValueError("Invalid or oversized file data.")
        try:
            contents = data.encode("utf-8") if encoding == "utf-8" else base64.b64decode(data, validate=True)
        except (UnicodeError, binascii.Error):
            raise ValueError("Invalid file data for this encoding.") from None
        if len(contents) > MCP_MAX_FILE_BYTES:
            raise ValueError("MCP file transfers are limited to 64 KiB; use noVNC Files for larger files.")
        upload(workspace, name, len(contents), io.BytesIO(contents), nullcontext, lambda: None)
        return {"name": name, "size": len(contents)}
    try:
        with download(workspace, name) as (stream, size):
            if size > MCP_MAX_FILE_BYTES:
                raise ValueError("MCP file transfers are limited to 64 KiB; use noVNC Files for larger files.")
            contents = stream.read(MCP_MAX_FILE_BYTES + 1)
    except OSError:
        raise ValueError("File is not available in RPA Exchange.") from None
    if len(contents) != size:
        raise ValueError("File size changed during download. Retry once the file is ready.")
    try:
        data = contents.decode("utf-8") if encoding == "utf-8" else base64.b64encode(contents).decode("ascii")
    except UnicodeError:
        raise ValueError("File is not UTF-8. Retry with encoding=base64.") from None
    return {"name": name, "size": size, "encoding": encoding, "data": data}


# Shared by the capability viewer and the authenticated recorder sidebar.
FILES_HTML = '''<details id="rpa-files" hidden>
<summary><strong>Files</strong> <small>RPA Exchange</small></summary>
<p>Put files in <strong>Home → RPA Exchange</strong> on the sandbox desktop to download them here.</p>
<div id="rpa-file-drop"><label for="rpa-file-input">Choose or drop a file</label>
<input id="rpa-file-input" type="file" aria-label="Choose a file to upload"></div>
<div class="rpa-file-actions"><button id="rpa-upload" type="button" disabled>Upload</button>
<button id="rpa-refresh" type="button">Refresh</button></div>
<small>No size limit · No overwrites</small>
<p id="rpa-file-status" role="status" aria-live="polite"></p>
<ul id="rpa-file-list" aria-label="Files in RPA Exchange"></ul>
</details>
<style>
#rpa-files {padding:12px;border:1px solid #7777;border-radius:8px;margin:8px 0;min-width:0}
#rpa-files summary {cursor:pointer} #rpa-files small {opacity:.8}
#rpa-files p {margin:8px 0;line-height:1.4}
#rpa-file-drop {padding:9px;border:1px dashed #888;border-radius:6px}
#rpa-file-drop.rpa-drag {outline:2px solid #58a6ff}
#rpa-file-input {display:block;max-width:100%;margin-top:5px}
.rpa-file-actions {display:flex;gap:8px;margin:8px 0}
#rpa-file-list {list-style:none;padding:0;margin:0;max-height:220px;overflow:auto}
#rpa-file-list li {display:flex;justify-content:space-between;align-items:center;gap:8px;padding:6px 0;border-top:1px solid #7776}
#rpa-file-list li span {overflow-wrap:anywhere;min-width:0}
#rpa-file-list li button {width:auto;flex:none}
</style>'''
FILES_JS = '''
{
const files = document.querySelector("#rpa-files");
if (files) {
  const note = document.querySelector("#rpa-file-status");
  const input = document.querySelector("#rpa-file-input");
  const upload = document.querySelector("#rpa-upload");
  const drop = document.querySelector("#rpa-file-drop");
  const list = document.querySelector("#rpa-file-list");
  const endpoint = files.dataset.endpoint || "./files";
  let csrf, pending;
  const request = (path, options = {}) => fetch(endpoint + path, {
    credentials: "same-origin", ...options,
    headers: {"X-RPA-File-Transfer": "1", ...options.headers}
  });
  async function check(r) {
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || "File exchange is unavailable.");
    return r;
  }
  const formatSize = size => size >= 1073741824 ? (size / 1073741824).toFixed(1) + " GiB"
    : size >= 1048576 ? (size / 1048576).toFixed(1) + " MiB"
    : size >= 1024 ? (size / 1024).toFixed(1) + " KiB" : size + " B";
  async function refresh() {
    const data = await (await check(await request(""))).json();
    csrf = data.csrf;
    const items = data.files.map(({name, size}) => {
      const li = document.createElement("li"), label = document.createElement("span");
      const button = document.createElement("button");
      label.textContent = name + " · " + formatSize(size);
      button.type = "button";
      button.textContent = "Download";
      button.setAttribute("aria-label", "Download " + name);
      li.append(label, button);
      button.onclick = () => {
        const href = endpoint + "/" + encodeURIComponent(name) + "?download=" + encodeURIComponent(csrf);
        const link = Object.assign(document.createElement("a"), {href, download:name, referrerPolicy:"no-referrer"});
        document.body.append(link);
        link.click();
        link.remove();
        note.textContent = "Download requested: " + name + ". Check your browser downloads.";
      };
      return li;
    });
    if (!items.length) {
      const empty = document.createElement("li");
      empty.textContent = "No downloadable files. Save a file to RPA Exchange and select Refresh.";
      items.push(empty);
    }
    list.replaceChildren(...items);
  }
  const refreshList = () => refresh().catch(e => { note.textContent = e.message; });
  files.hidden = false;
  if (files.open) refreshList();
  files.addEventListener("toggle", () => { if (files.open) refreshList(); });
  document.querySelector("#rpa-refresh").onclick = refreshList;
  const select = file => {
    pending = file;
    upload.disabled = !file;
    note.textContent = file ? "Ready to upload: " + file.name : "";
  };
  input.onchange = () => select(input.files[0]);
  drop.addEventListener("dragover", e => { e.preventDefault(); drop.classList.add("rpa-drag"); });
  drop.addEventListener("dragleave", () => drop.classList.remove("rpa-drag"));
  drop.addEventListener("drop", e => {
    e.preventDefault();
    drop.classList.remove("rpa-drag");
    select(e.dataTransfer.files[0]);
  });
  upload.onclick = async () => {
    const file = pending;
    if (!file) return;
    upload.disabled = true;
    note.textContent = "Uploading " + file.name + "…";
    try {
      if (!csrf) await refresh();
      await check(await request("/" + encodeURIComponent(file.name), {
        method:"POST", headers:{"Content-Type":"application/octet-stream", "X-RPA-CSRF":csrf},
        body:file
      }));
      if (pending === file) { input.value = ""; pending = undefined; }
      note.textContent = "Uploaded to RPA Exchange: " + file.name;
      await refresh();
    } catch (e) { note.textContent = e.message; }
    finally { upload.disabled = !pending; }
  };
}
}
'''
