"""Authenticated, loopback-only multi-workspace noVNC viewer.

The catalog is supplied by the host, never by browser query parameters. Each
WebSocket retains its own target, avoiding cross-workspace routing races.
"""
import argparse
from contextlib import redirect_stdout
from hashlib import sha256
import hmac
from http.cookies import SimpleCookie, CookieError
import json
import mimetypes
import os
from pathlib import Path
import secrets
import socket
from socketserver import TCPServer
import threading
from urllib.parse import parse_qs, urlparse
import webbrowser
import urllib.request

from editor_recorder import request_editor_recorder
from multiview_ui import HTML, CSS, JS


def normalize_entries(entries):
    """Accept the broker catalog or explicit viewer targets without exposing secrets."""
    if not isinstance(entries, list):
        raise ValueError("The desktop catalog must be a list.")
    targets = {}
    for item in entries:
        if not isinstance(item, dict):
            raise ValueError("Each desktop must be an object.")
        path = str(Path(item["path"]).resolve()) if item.get("path") else ""
        identifier = str(item.get("id") or sha256(os.fsencode(path)).hexdigest()[:16])
        if not path and not item.get("id"):
            raise ValueError("Each desktop needs a workspace path or ID.")
        env = item.get("env") or {}
        host = str(item.get("host") or env.get("RPA_VNC_HOST") or "127.0.0.1")
        port = int(item.get("port") or env.get("RPA_VNC_PORT") or 5900)
        if not 1 <= port <= 65535:
            raise ValueError("VNC ports must be between 1 and 65535.")
        if identifier in targets:
            raise ValueError("Desktop IDs must be unique.")
        targets[identifier] = {
            "id": identifier, "name": str(item.get("name") or (Path(path).name if path else identifier)),
            "host": host, "port": port, "path": path,
            "password": item.get("password", env.get("RPA_SESSION_VNC_PASSWORD", env.get("VNC_PASSWORD"))),
            "state": str(item.get("state") or "Ready"), "web_url": str(item.get("web_url") or ""),
            "number": item.get("number"), "control_url": str(item.get("control_url") or ""),
            "operator": item.get("operator") is True,
            "editor_recorder": item.get("editor_recorder") is True,
        }
    return targets



class MultiViewServer:
    def __init__(self, entries=None, *, web_assets=None):
        self._provider = entries if callable(entries) else None
        self._entries = normalize_entries([] if callable(entries) else (entries or []))
        self._lock = threading.RLock()
        self._credentials = {}
        self._credential_lock = threading.Lock()
        self._token = secrets.token_urlsafe(32)
        self._httpd = None
        self._thread = None
        self._sockets = set()
        self._connections = {}
        self.web_assets = Path(web_assets) if web_assets else None
        self.studio = None
        self.vscode_studio = False

    def set_entries(self, entries):
        parsed = normalize_entries(entries)
        with self._lock:
            self._entries = parsed
            self._credentials = {key: value for key, value in self._credentials.items() if key[0] in parsed}
            for sock, (identifier, host, port) in list(self._connections.items()):
                target = parsed.get(identifier)
                if target is None or (target["host"], target["port"]) != (host, port):
                    try:
                        sock.shutdown(socket.SHUT_RDWR)
                    except OSError:
                        pass

    def targets(self):
        if self._provider:
            self.set_entries(self._provider())
        with self._lock:
            return {key: dict(value) for key, value in self._entries.items()}

    def target(self, identifier):
        target = self.targets().get(identifier)
        if target is None:
            raise KeyError("Unknown desktop.")
        return target

    def password(self, identifier):
        target = self.target(identifier)
        if target["password"] is not None:
            return str(target["password"])
        if not target["path"]:
            return ""
        workspace = Path(target["path"])
        external = workspace / "external-vnc.json"
        metadata = external if external.exists() else workspace / "config/sandbox.json"
        if not metadata.exists():
            return ""
        with self._credential_lock:
            key = (identifier, target["host"], target["port"],
                   metadata.stat().st_mtime_ns)
            if key not in self._credentials:
                from sandbox_runtime import connection_info
                connection = connection_info(target["path"])
                if (connection["host"], connection["port"]) != (target["host"], target["port"]):
                    raise ValueError("The saved desktop target changed. Refresh workspace settings.")
                self._credentials[key] = connection["password"]
            return self._credentials[key]

    def control(self, identifier, action=None):
        target = self.target(identifier)
        base = target["control_url"].rstrip("/")
        parsed = urlparse(base)
        if parsed.scheme != "http" or parsed.hostname not in ("localhost", "127.0.0.1", "::1"):
            return {"available": False}
        if action is None:
            path, payload = "/api/state", None
        elif action == "pause":
            path, payload = "/api/replay/vkbd/pause", {"reason": "manual", "prompt": "Replay paused from Multi-View."}
        elif action in ("resume", "abort"):
            path, payload = "/api/replay/vkbd/resume", {"action": action}
        else:
            raise ValueError("Unknown replay action.")
        request = urllib.request.Request(base + path,
            data=json.dumps(payload).encode() if payload is not None else None,
            headers={"Content-Type": "application/json"})
        # Local controls never go through the user's HTTP proxy.
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=3) as response:
            data = json.load(response)
        if action is not None:
            return {"ok": True}
        pause = data.get("replay_vkbd") or data.get("vkbd_pause") or data.get("replay_pause") or {}
        return {"available": True, "recording": bool(data.get("recording")),
                "replaying": bool(data.get("replaying")), "paused": bool(pause.get("paused")),
                "handover": bool(data.get("cua_handover")), "pause_reason": str(pause.get("reason") or "")}

    @property
    def port(self):
        return self._httpd.server_address[1] if self._httpd else None

    def browser_url(self):
        if not self._httpd:
            raise RuntimeError("Start the viewer first.")
        return f"http://127.0.0.1:{self.port}/session/{self._token}"

    def start(self):
        if self._httpd:
            return self.browser_url()
        from websockify.websocketproxy import LibProxyServer, ProxyRequestHandler
        if self.web_assets is None:
            from novnc import server_path
            self.web_assets = Path(server_path)
        if not (self.web_assets / "core/rfb.js").is_file():
            raise RuntimeError("noVNC assets are missing. Install the workspace requirements.")
        owner = self

        class Handler(ProxyRequestHandler):
            def log_message(self, *args):
                pass

            def allowed(self):
                try:
                    cookies = SimpleCookie(self.headers.get("Cookie", ""))
                except CookieError:
                    return False
                cookie = cookies.get(f"rpa_multi_{owner.port}")
                return cookie is not None and hmac.compare_digest(cookie.value, owner._token)

            def same_origin(self):
                host = self.headers.get("Host", "").lower()
                if host not in {f"127.0.0.1:{owner.port}", f"localhost:{owner.port}"}:
                    return False
                origin = self.headers.get("Origin")
                return not origin or origin == f"http://{host}"

            def send_body(self, code, body, content_type="application/json; charset=utf-8"):
                raw = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
                self.send_response(code)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(raw)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("Referrer-Policy", "no-referrer")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self' ws://127.0.0.1:* ws://localhost:*; img-src 'self' data: blob:; frame-ancestors 'none'")
                self.end_headers()
                self.wfile.write(raw)

            def do_GET(self):
                parsed = urlparse(self.path)
                if not self.same_origin():
                    self.send_error(403)
                    return
                if parsed.path.startswith("/session/") and hmac.compare_digest(parsed.path[9:], owner._token):
                    self.send_response(303)
                    self.send_header("Location", "/")
                    self.send_header("Set-Cookie", f"rpa_multi_{owner.port}={owner._token}; HttpOnly; SameSite=Strict; Path=/")
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("Referrer-Policy", "no-referrer")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                if not self.allowed():
                    self.send_error(403)
                    return
                if parsed.path == "/api/desktops":
                    try:
                        rows = [{key: target[key] for key in ("id", "name", "host", "port", "state", "web_url", "number", "editor_recorder")}
                                for target in owner.targets().values()]
                        if owner.studio:
                            for row in rows:
                                row["operator"] = owner.studio.entries[row["id"]].get("operator") is True
                        self.send_body(200, {"desktops": rows})
                    except (OSError, ValueError, TypeError):
                        self.send_body(500, {"error": "Could not read workspace desktops. Refresh the desktop catalog."})
                    return
                if parsed.path == "/api/state":
                    try:
                        identifier = parse_qs(parsed.query).get("id", [""])[0]
                        self.send_body(200, owner.control(identifier))
                    except KeyError:
                        self.send_error(404)
                    except Exception:
                        self.send_body(200, {"available": False})
                    return
                if parsed.path == "/api/credentials":
                    if self.headers.get("X-RPA-Viewer") != "1" or self.headers.get("Sec-Fetch-Site") not in (None, "same-origin"):
                        self.send_error(403)
                        return
                    identifier = parse_qs(parsed.query).get("id", [""])[0]
                    try:
                        self.send_body(200, {"password": owner.password(identifier)})
                    except KeyError:
                        self.send_error(404)
                    except Exception:
                        self.send_body(503, {"error": "Could not read VNC credentials. Start this workspace sandbox or enter its password."})
                    return
                if parsed.path == "/":
                    html = HTML
                    if owner.studio:
                        from recorder_studio_ui import SECTION
                        if owner.vscode_studio:
                            html = html.replace('<body>', '<body class="vscode-studio">').replace(
                                'RPA Sandbox · Multi-View', 'RPA Sandbox · Recorder Studio').replace(
                                'Focus &amp; control', 'Focus').replace(
                                'Select a desktop to focus and control it.', 'Select a desktop to focus it.')
                        html = html.replace("</head>", '<link rel="stylesheet" href="/studio.css"></head>').replace(
                            '<main id="grid"', SECTION + '<main id="grid"')
                    self.send_body(200, html.encode("utf-8"), "text/html; charset=utf-8")
                    return
                if parsed.path in ("/multiview.js", "/multiview.css"):
                    body, kind = (JS, "text/javascript") if parsed.path.endswith(".js") else (CSS, "text/css")
                    if owner.studio and parsed.path.endswith(".js"):
                        from recorder_studio_ui import SCRIPT
                        body += SCRIPT
                    self.send_body(200, body.encode("utf-8"), kind)
                    return
                if owner.studio and parsed.path == "/studio.css":
                    from recorder_studio_ui import CSS as STUDIO_CSS
                    self.send_body(200, STUDIO_CSS.encode(), "text/css")
                    return
                if parsed.path.startswith(("/core/", "/vendor/")):
                    file = (owner.web_assets / parsed.path[1:]).resolve()
                    if not file.is_relative_to(owner.web_assets.resolve()):
                        self.send_error(404)
                        return
                else:
                    self.send_error(404)
                    return
                if not file.is_file():
                    self.send_error(404)
                    return
                content_type = "text/javascript" if file.suffix == ".js" else mimetypes.guess_type(str(file))[0] or "application/octet-stream"
                self.send_body(200, file.read_bytes(), content_type)

            def do_POST(self):
                if not self.same_origin() or not self.allowed() or self.headers.get("X-RPA-Viewer") != "1":
                    self.send_error(403)
                    return
                route = urlparse(self.path).path
                if owner.studio and route == "/api/studio":
                    try:
                        length = int(self.headers.get("Content-Length", "0"))
                        if not 0 < length <= 6 * 1024 * 1024:
                            raise ValueError("The request is too large.")
                        self.send_body(200, owner.studio.action(json.loads(self.rfile.read(length))))
                    except (KeyError, TypeError, ValueError) as exc:
                        self.send_body(400, {"error": str(exc)})
                    except Exception:
                        self.send_body(503, {"error": "Recorder operation failed. Review the draft or try again."})
                    return
                if route not in ("/api/control", "/api/editor-recorder"):
                    self.send_error(404)
                    return
                try:
                    length = int(self.headers.get("Content-Length", "0"))
                    if not 0 < length <= 4096:
                        raise ValueError("Invalid request size.")
                    data = json.loads(self.rfile.read(length))
                    if route == "/api/editor-recorder":
                        target = owner.target(str(data.get("id", "")))
                        if not target["editor_recorder"]:
                            raise ValueError("This desktop has no local editor recorder.")
                        request_editor_recorder(Path(target["path"]), target["id"])
                        self.send_body(200, {"ok": True})
                        return
                    action = data.get("action")
                    if action not in ("pause", "resume", "abort"):
                        raise ValueError("Unknown replay action.")
                    result = owner.control(str(data.get("id", "")), action)
                    self.send_body(200, result)
                except (KeyError, ValueError, TypeError):
                    self.send_body(400, {"error": "Invalid desktop or action."})
                except Exception:
                    self.send_body(503, {"error": "The recorder is unavailable. Open its toolbar and try again."})

            def do_HEAD(self):
                self.send_error(405)

            def handle_upgrade(self):
                parsed = urlparse(self.path)
                if parsed.path != "/ws" or not self.allowed() or not self.same_origin():
                    self.send_error(403)
                    return
                try:
                    self.desktop = owner.target(parse_qs(parsed.query).get("id", [""])[0])
                except (KeyError, ValueError):
                    self.send_error(404)
                    return
                super().handle_upgrade()

            def new_websocket_client(self):
                # Never modify server.target_host/port: concurrent clients have independent targets.
                try:
                    target = socket.create_connection((self.desktop["host"], self.desktop["port"]), timeout=8)
                    target.settimeout(None)
                    target.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                except OSError:
                    raise self.CClose(1011, "The desktop is unavailable")
                with owner._lock:
                    current = owner._entries.get(self.desktop["id"])
                    if current is None or (current["host"], current["port"]) != (self.desktop["host"], self.desktop["port"]):
                        target.close()
                        raise self.CClose(1001, "Desktop connection changed")
                    owner._sockets.add(target)
                    owner._sockets.add(self.request)
                    owner._connections[target] = (self.desktop["id"], self.desktop["host"], self.desktop["port"])
                try:
                    self.do_proxy(target)
                except OSError as exc:
                    # Windows recv() raises WSAESHUTDOWN when catalog revocation
                    # shuts down the target; POSIX returns EOF. Both must send a
                    # WebSocket close frame rather than dropping the browser socket.
                    with owner._lock:
                        current = owner._entries.get(self.desktop["id"])
                        revoked = current is None or (current["host"], current["port"]) != (self.desktop["host"], self.desktop["port"])
                    raise self.CClose(1001 if revoked else 1011, "Desktop connection closed") from exc
                finally:
                    with owner._lock:
                        owner._sockets.discard(target)
                        owner._sockets.discard(self.request)
                        owner._connections.pop(target, None)
                    try:
                        target.shutdown(socket.SHUT_RDWR)
                    except OSError:
                        pass
                    target.close()

        class LoopbackProxyServer(LibProxyServer):
            def server_bind(self):
                # HTTPServer normally reverse-resolves its address here. This
                # fixed loopback service needs no DNS; macOS may block for tens
                # of seconds resolving 127.0.0.1 on some network configurations.
                TCPServer.server_bind(self)
                self.server_name = "localhost"
                self.server_port = self.server_address[1]

        self._httpd = LoopbackProxyServer(Handler, listen_host="127.0.0.1", listen_port=0, web="")
        self._httpd.only_upgrade = False
        self._httpd.daemon_threads = True
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
        self._thread.start()
        return self.browser_url()

    def stop(self):
        if self._httpd:
            with self._lock:
                for sock in self._sockets.copy():
                    try:
                        sock.shutdown(socket.SHUT_RDWR)
                    except OSError:
                        pass
                self._sockets.clear()
            self._httpd.shutdown()
            self._httpd.server_close()
            self._httpd = None
            self._thread.join(timeout=2)
            self._thread = None


def main():
    parser = argparse.ArgumentParser(description="Open the RPA Sandbox multi-desktop viewer")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--catalog-stdin", action="store_true")
    source.add_argument("--studio-stdin", action="store_true")
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args()
    import sys
    viewer = None
    try:
        line = sys.stdin.readline()
        options = json.loads(line)
        if args.studio_stdin:
            from recorder_studio import Studio, add_agent_entries
            entries = add_agent_entries(options["entries"], options.get("agent_root"))
            viewer = MultiViewServer(entries)
            viewer.vscode_studio = options.get("vscode") is True
            viewer.studio = Studio(viewer, entries, options["library"], options["drafts"])
        else:
            viewer = MultiViewServer(options)
        # Some websockify platforms print import diagnostics to stdout. Keep
        # this pipe exclusively for the host readiness protocol.
        with redirect_stdout(sys.stderr):
            url = viewer.start()
        print(json.dumps({"url": url, "port": viewer.port}), flush=True)
        if args.open:
            webbrowser.open(url)
        for line in sys.stdin:
            if line.strip() and not args.studio_stdin:
                viewer.set_entries(json.loads(line))
    except (OSError, ValueError, ImportError) as exc:
        print(f"Multi-view could not start: {exc}", file=sys.stderr)
        return 1
    finally:
        if viewer:
            try:
                if viewer.studio:
                    viewer.studio.shutdown()
            finally:
                viewer.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
