"""Opt-in loopback noVNC viewer for capability-scoped POSIX sandboxes."""
from contextlib import contextmanager, suppress
from hashlib import sha256
from http.cookies import CookieError, SimpleCookie
import json
import mimetypes
import os
from pathlib import Path
import re
import secrets
import socket
from socketserver import TCPServer
from subprocess import SubprocessError
import threading
import time
from urllib.parse import quote

import viewer_files

from sandbox_runtime import live_connection_info, write_json
from shared_worker import locked

TICKET_TTL = 60
SESSION_TTL = 900
MAX_GRANTS = 128
SECRET = re.compile(r"[A-Za-z0-9_-]{43}")
VIEW = re.compile(r"/view/([a-f0-9]{32})/(.*)")
COOKIE = "rpa_view_session"
HTML = b'''<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>RPA Sandbox</title><style>
body{margin:0;background:#18181b;color:#fff;font:14px system-ui}
header{display:flex;align-items:center;gap:12px;padding:8px;border-bottom:1px solid #444}
#layout{display:flex;height:calc(100dvh - 46px)}
#screen{flex:1;min-width:0;background:#111}
#sidebar{width:min(300px,36vw);box-sizing:border-box;overflow:auto;padding:12px;background:#252529;border-left:1px solid #444}
#sidebar input{max-width:100%}#sidebar ul{padding-left:17px;overflow-wrap:anywhere}
button{cursor:pointer}button:disabled{cursor:default}
</style>
<header><div id="status" role="status">Connecting to RPA Sandbox...</div>
<button id="view-fullscreen" type="button">Full screen</button>
<button id="view-sidebar" type="button" aria-controls="sidebar" aria-expanded="true">Sidebar</button></header>
<main id="layout"><div id="screen"></div>
<aside id="sidebar" aria-label="Desktop sidebar"><h2>Desktop</h2><p>Use the screen to interact with this sandbox.</p>
<!--exchange--></aside></main>
<script type="module" src="./viewer.js"></script>'''
BOOT = b'''const token = location.hash.slice(1);
history.replaceState(null, "", location.pathname);
const status = document.querySelector("#status");
try {
  const r = await fetch("/redeem", {method: "POST", headers: {"Content-Type": "text/plain"},
    body: token, credentials: "same-origin"});
  if (!r.ok) throw Error();
  location.replace((await r.json()).url);
} catch { status.textContent = "This viewer link is invalid, expired, or already used. Request a new link."; }
'''
FILES_HTML = b'''<details id="files" hidden open>
<summary>Files</summary><p>Sandbox home &rarr; RPA Exchange. Up to 16 MiB per file.</p>
<input id="file-input" type="file" aria-label="Choose a file to upload"><button id="upload">Upload</button>
<button id="refresh-files">Refresh</button><p id="file-status" role="status"></p><ul id="file-list"></ul></details>'''
CLIENT = b'''import RFB from "./core/rfb.js";
const status = document.querySelector("#status");
const sidebar = document.querySelector("#sidebar");
const sidebarToggle = document.querySelector("#view-sidebar");
sidebarToggle.onclick = () => {
  sidebar.hidden = !sidebar.hidden;
  sidebarToggle.setAttribute("aria-expanded", String(!sidebar.hidden));
};
const fullscreen = document.querySelector("#view-fullscreen");
fullscreen.hidden = !document.fullscreenEnabled;
fullscreen.onclick = async () => {
  try {
    if (document.fullscreenElement) await document.exitFullscreen();
    else await document.documentElement.requestFullscreen();
  } catch { status.textContent = "Full screen is unavailable."; }
};
document.addEventListener("fullscreenchange", () => {
  fullscreen.textContent = document.fullscreenElement ? "Exit full screen" : "Full screen";
});
try {
  const r = await fetch("./credentials", {credentials: "same-origin"});
  if (!r.ok) throw Error();
  const url = new URL("./ws", location.href);
  url.protocol = location.protocol === "https:" ? "wss:" : "ws:";
  const rfb = new RFB(document.querySelector("#screen"), url.href, {credentials: await r.json()});
  rfb.scaleViewport = true;
  rfb.addEventListener("connect", () => { status.textContent = "RPA Sandbox connected"; });
  rfb.addEventListener("disconnect", () => { status.textContent = "Viewer disconnected. Request a new link if needed."; });
  rfb.addEventListener("securityfailure", () => { status.textContent = "Desktop authentication failed."; });
} catch { status.textContent = "Desktop unavailable. Request a new viewer link."; }
'''
FILES_JS = b'''
const files = document.querySelector("#files");
const note = document.querySelector("#file-status");
const input = document.querySelector("#file-input");
let csrf;
function request(path, options = {}) {
  return fetch("./files" + path, {credentials: "same-origin", ...options,
    headers: {"X-RPA-File-Transfer": "1", ...options.headers}});
}
async function check(r) {
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || "File exchange is unavailable.");
  return r;
}
async function refresh() {
  const data = await (await check(await request(""))).json();
  csrf = data.csrf;
  const items = data.files.map(({name, size}) => {
    const li = document.createElement("li"), button = document.createElement("button");
    button.textContent = "Download " + name;
    li.append(button, " " + size + " bytes");
    button.onclick = async () => {
      try {
        const r = await check(await request("/" + encodeURIComponent(name)));
        const url = URL.createObjectURL(await r.blob());
        const a = Object.assign(document.createElement("a"), {href: url, download: name});
        a.click();
        setTimeout(() => URL.revokeObjectURL(url), 30000);
        note.textContent = "Downloaded " + name;
      } catch (e) { note.textContent = e.message; }
    };
    return li;
  });
  document.querySelector("#file-list").replaceChildren(...items);
}
files.hidden = false;
refresh().catch(e => { note.textContent = e.message; });
files.addEventListener("toggle", () => { if (files.open) refresh().catch(e => { note.textContent = e.message; }); });
document.querySelector("#refresh-files").onclick = () => refresh().catch(e => { note.textContent = e.message; });
document.querySelector("#upload").onclick = async ({currentTarget: button}) => {
  const file = input.files[0];
  if (!file) return;
  if (file.size > 16 * 1024 * 1024) { note.textContent = "File exceeds the 16 MiB limit."; return; }
  button.disabled = true;
  try {
    if (!csrf) await refresh();
    await check(await request("/" + encodeURIComponent(file.name), {
      method: "POST", headers: {"Content-Type": "application/octet-stream", "X-RPA-CSRF": csrf},
      body: file
    }));
    input.value = "";
    note.textContent = "Uploaded " + file.name;
    await refresh();
  } catch (e) { note.textContent = e.message; }
  finally { button.disabled = false; }
};
'''



def configured_port(env):
    value = env.get("RPA_VIEWER_PORT", "")
    if not value:
        return None
    if not value.isascii() or not value.isdecimal() or not 1024 <= int(value) <= 65535:
        raise ValueError("RPA_VIEWER_PORT must be between 1024 and 65535.")
    return int(value)


def generation(workspace):
    state = workspace / "config" / "sandbox.json"
    try:
        with state.open(encoding="utf-8") as stream:
            metadata = os.fstat(stream.fileno())
            if json.load(stream).get("status") == "running":
                from human_control import epoch
                return [metadata.st_ino, metadata.st_mtime_ns, epoch(workspace)]
    except (OSError, ValueError, RuntimeError):
        pass
    return None


class Grants:
    def __init__(self, root):
        self.root = root
        self.folder = root / "viewer-grants"
        self.folder.mkdir(mode=0o700, exist_ok=True)
        if self.folder.is_symlink() or self.folder.stat().st_mode & 0o077:
            raise ValueError("Viewer grants directory must be private.")

    def issue(self, workspace):
        current = generation(workspace)
        if not current:
            raise ValueError("Start the sandbox before opening its viewer.")
        now = time.time()
        with locked(self.folder / ".lock"):
            total = 0
            for entry in self.folder.glob("*.json"):
                if now - entry.stat().st_mtime >= TICKET_TTL:
                    entry.unlink()
                else:
                    total += 1
            if total >= MAX_GRANTS:
                raise ValueError("Too many pending viewer links. Try again in a minute.")
            secret = secrets.token_urlsafe(32)
            write_json(self.path(secret), {"sandbox": workspace.name, "generation": current, "expires": now + TICKET_TTL})
            return secret

    def path(self, secret):
        return self.folder / (sha256(secret.encode("ascii")).hexdigest() + ".json")

    def consume(self, secret):
        if not SECRET.fullmatch(secret):
            return None
        with locked(self.folder / ".lock"):
            path = self.path(secret)
            try:
                record = json.loads(path.read_text())
            except FileNotFoundError:
                return None
            path.unlink()
        if record["expires"] <= time.time():
            return None
        workspace = self.root / "sandboxes" / record["sandbox"]
        if generation(workspace) != record["generation"]:
            return None
        return workspace, record["generation"]


def serve(root, port, *, web_assets=None, resolve=live_connection_info, file_exchange=None):
    """Serve HTTP and WebSocket over the same fixed loopback port."""
    from websockify.websocketproxy import LibProxyServer, ProxyRequestHandler
    if web_assets is None:
        from novnc import server_path
        web_assets = Path(server_path)
    web_assets = web_assets.resolve()
    if not (web_assets / "core/rfb.js").is_file():
        raise RuntimeError("noVNC assets are missing.")
    if file_exchange is None:
        file_exchange = os.environ.get("RPA_VIEWER_FILES") == "1"
    grants = Grants(root)
    transfers = threading.BoundedSemaphore(4)
    sessions = {}
    guard = threading.Lock()

    class Handler(ProxyRequestHandler):
        def log_message(self, *args):
            pass

        def valid_host(self, require_origin=False):
            host = f"127.0.0.1:{self.server.server_port}"
            origin = self.headers.get("Origin")
            return self.headers.get("Host") == host and (
                origin == f"http://{host}" if require_origin else origin in (None, f"http://{host}"))

        def body(self, status, payload=b"", kind="text/plain; charset=utf-8", cookie=None, download=None):
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy",
                             "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                             "connect-src 'self' ws://127.0.0.1:" + str(self.server.server_port) +
                             "; img-src 'self' data: blob:; frame-ancestors 'none'; base-uri 'none'")
            if download:
                self.send_header("Content-Disposition", "attachment; filename*=UTF-8''" + quote(download, safe=""))
            if cookie:
                self.send_header("Set-Cookie", cookie)
            self.end_headers()
            self.wfile.write(payload)

        def lookup(self):
            match = VIEW.fullmatch(self.path)
            if not match:
                return None
            try:
                cookie = SimpleCookie(self.headers.get("Cookie", "")).get(COOKIE)
            except CookieError:
                return None
            if cookie is None:
                return None
            with guard:
                session = sessions.get(match[1])
            if not session:
                return None
            secret, deadline, workspace, epoch, target, csrf = session
            if (not SECRET.fullmatch(cookie.value) or not secrets.compare_digest(secret, cookie.value)
                    or deadline <= time.monotonic() or generation(workspace) != epoch):
                return None
            return match[2], deadline, target, workspace, epoch, csrf

        def json_response(self, code, value):
            return self.body(code, json.dumps(value).encode(), "application/json")

        def transfer(self, result, *, write=False):
            name, deadline, _, workspace, epoch, csrf = result
            if (not file_exchange or not (name == "files" or name.startswith("files/"))
                    or self.headers.get("X-RPA-File-Transfer") != "1"
                    or self.headers.get("Sec-Fetch-Site") not in (None, "same-origin")):
                return self.json_response(403, {"error": "File exchange is not authorized."})
            if write and (not self.valid_host(require_origin=True)
                          or not secrets.compare_digest(csrf, self.headers.get("X-RPA-CSRF", "").encode("utf-8"))):
                return self.json_response(403, {"error": "File exchange is not authorized."})
            if not transfers.acquire(blocking=False):
                return self.json_response(429, {"error": "Too many active file transfers."})
            @contextmanager
            def finish():
                from human_control import input_guard
                with input_guard(workspace, expected=epoch[2]):
                    if deadline <= time.monotonic() or generation(workspace) != epoch:
                        raise viewer_files.Rejected(403, "This viewer session expired.")
                    yield

            try:
                if not write and name == "files":
                    files = viewer_files.list_files(workspace)
                    if generation(workspace) != epoch:
                        raise viewer_files.Rejected(403, "This viewer session expired.")
                    return self.json_response(200, {"files": files, "csrf": csrf.decode("ascii")})
                if not name.startswith("files/"):
                    raise viewer_files.Rejected(400, "A file name is required.")
                leaf = viewer_files.filename(name[len("files/"):])
                if write:
                    sizes = self.headers.get_all("Content-Length") or []
                    if (self.headers.get("Transfer-Encoding") or self.headers.get("Expect") or len(sizes) != 1 or not sizes[0].isascii()
                            or not sizes[0].isdecimal() or len(sizes[0]) > 10
                            or self.headers.get("Content-Type") != "application/octet-stream"):
                        raise viewer_files.Rejected(400, "A binary upload with declared length is required.")
                    size = int(sizes[0])
                    if size > viewer_files.MAX_FILE:
                        raise viewer_files.Rejected(413, "File exceeds the transfer limit.")
                    self.connection.settimeout(5)
                    viewer_files.upload(workspace, leaf, size, self.rfile, finish)
                    return self.json_response(201, {"name": leaf})
                data = viewer_files.download(workspace, leaf)
                if generation(workspace) != epoch:
                    raise viewer_files.Rejected(403, "This viewer session expired.")
                self.connection.settimeout(10)
            except viewer_files.Rejected as exc:
                return self.json_response(exc.status, {"error": str(exc)})
            except TimeoutError:
                return self.json_response(408, {"error": "Upload timed out."})
            except FileNotFoundError:
                return self.json_response(404, {"error": "File not found."})
            except (OSError, ValueError, RuntimeError, KeyError):
                return self.json_response(403, {"error": "The exchange path or viewer session is unavailable."})
            else:
                return self.body(200, data, "application/octet-stream", download=leaf)
            finally:
                transfers.release()

        def do_POST(self):
            if self.path != "/redeem":
                self.close_connection = True
                result = self.lookup() if self.valid_host(require_origin=True) else None
                return self.transfer(result, write=True) if result else self.body(403)
            if not self.valid_host(require_origin=True):
                return self.body(403)
            if self.headers.get("Content-Length") != "43":
                return self.body(400)
            try:
                grant = grants.consume(self.rfile.read(43).decode("ascii"))
                if grant is None:
                    return self.body(403)
                workspace, epoch = grant
                target = resolve(workspace)
                if (target["host"] != "127.0.0.1" or not 1 <= target["port"] <= 65535
                        or generation(workspace) != epoch):
                    return self.body(503)
            except (OSError, ValueError, RuntimeError, KeyError, SubprocessError):
                return self.body(503)
            with guard:
                now = time.monotonic()
                for key in list(sessions):
                    if sessions[key][1] <= now:
                        del sessions[key]
                if len(sessions) >= MAX_GRANTS:
                    return self.body(429)
                handle, secret = secrets.token_hex(16), secrets.token_urlsafe(32)
                sessions[handle] = secret, now + SESSION_TTL, workspace, epoch, target, secrets.token_urlsafe(32).encode("ascii")
            path = f"/view/{handle}/"
            self.body(200, json.dumps({"url": path}).encode(), "application/json",
                      f"{COOKIE}={secret}; HttpOnly; SameSite=Strict; Max-Age={SESSION_TTL}; Path={path}")

        def do_GET(self):
            if not self.valid_host():
                return self.body(403)
            if self.path == "/open/":
                return self.body(200, HTML, "text/html; charset=utf-8")
            if self.path == "/open/viewer.js":
                return self.body(200, BOOT, "text/javascript")
            result = self.lookup()
            if result is None:
                return self.body(403)
            name, _, target, _, _, _ = result
            if not name:
                return self.body(200, HTML.replace(b"<!--exchange-->", FILES_HTML if file_exchange else b""), "text/html; charset=utf-8")
            if name == "viewer.js":
                return self.body(200, CLIENT + (FILES_JS if file_exchange else b""), "text/javascript")
            if name == "files" or name.startswith("files/"):
                return self.transfer(result)
            if name == "credentials":
                if self.headers.get("Sec-Fetch-Site") not in (None, "same-origin"):
                    return self.body(403)
                return self.body(200, json.dumps({"password": target["password"]}).encode(), "application/json")
            if name.startswith(("core/", "vendor/")) and "%" not in name:
                file = (web_assets / name).resolve()
                if file.is_relative_to(web_assets) and file.is_file():
                    kind = "text/javascript" if file.suffix == ".js" else mimetypes.guess_type(str(file))[0]
                    return self.body(200, file.read_bytes(), kind or "application/octet-stream")
            return self.body(404)

        def do_HEAD(self):
            self.body(405)

        def handle_upgrade(self):
            self.viewer = self.lookup() if self.valid_host(require_origin=True) else None
            if not self.viewer or self.viewer[0] != "ws":
                self.body(403)
                return
            super().handle_upgrade()

        def new_websocket_client(self):
            _, deadline, target, workspace, epoch, _ = self.viewer
            try:
                peer = socket.create_connection(("127.0.0.1", target["port"]), timeout=5)
            except OSError as exc:
                raise self.CClose(1011, "Desktop unavailable") from exc
            peer.settimeout(None)

            def expire():
                with suppress(OSError):
                    peer.shutdown(socket.SHUT_RDWR)

            end = threading.Event()
            def watch():
                while not end.wait(0.2):
                    if deadline <= time.monotonic() or generation(workspace) != epoch:
                        expire()
                        return
            watcher = threading.Thread(target=watch, daemon=True)
            watcher.start()
            try:
                self.do_proxy(peer)
            finally:
                end.set()
                peer.close()

    class Loopback(LibProxyServer):
        def server_bind(self):
            TCPServer.server_bind(self)
            self.server_name = "localhost"
            self.server_port = self.server_address[1]

    server = Loopback(Handler, listen_host="127.0.0.1", listen_port=port, web="")
    server.only_upgrade = False
    server.daemon_threads = True
    return server
