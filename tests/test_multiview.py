"""Multi-view isolation, authentication and concurrent target routing."""
import http.client
import importlib.util
import json
from pathlib import Path
import socket
import sys
import threading
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "integrations/rpa-mcp"))
from multiview import MultiViewServer, normalize_entries


class CatalogTests(unittest.TestCase):
    def test_catalog_keeps_distinct_workspace_targets(self):
        entries = normalize_entries([{"path": str(Path("/tmp/one").resolve()), "env": {"RPA_VNC_PORT": "5901"}},
                                     {"path": str(Path("/tmp/two").resolve()), "env": {"RPA_VNC_PORT": "5902"}}])
        self.assertEqual(len(entries), 2)
        self.assertEqual({x["port"] for x in entries.values()}, {5901, 5902})
        with self.assertRaises(ValueError):
            normalize_entries([{"id": "one", "port": 65536}])
        with self.assertRaises(ValueError):
            normalize_entries([{"id": "one"}, {"id": "one"}])


@unittest.skipUnless(all(importlib.util.find_spec(name) for name in ("novnc", "websockify", "websocket")),
                     "Viewer dependencies required")
class ViewerTests(unittest.TestCase):
    def setUp(self):
        self.server = MultiViewServer([{"id": "one", "name": "First", "host": "127.0.0.1", "port": 5901, "password": "not-public"}])
        self.url = self.server.start()
        self.addCleanup(self.server.stop)
        response, _ = self.request(self.url.split(str(self.server.port), 1)[1])
        self.cookie = response.getheader("Set-Cookie").split(";", 1)[0]

    def request(self, path, headers=None, method="GET", body=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.server.port)
        connection.request(method, path, body=body, headers=headers or {})
        response = connection.getresponse()
        data = response.read()
        connection.close()
        return response, data

    def test_auth_origin_and_secret_boundaries(self):
        self.assertEqual(self.request("/api/desktops")[0].status, 403)
        headers = {"Cookie": self.cookie}
        response, raw = self.request("/api/desktops", headers)
        self.assertEqual(response.status, 200)
        self.assertNotIn(b"not-public", raw)
        self.assertNotIn(b"control_url", raw)
        self.assertEqual(self.request("/api/credentials?id=one", headers)[0].status, 403)
        headers["X-RPA-Viewer"] = "1"
        self.assertEqual(json.loads(self.request("/api/credentials?id=one", headers)[1])["password"], "not-public")
        headers["Origin"] = "https://attacker.example"
        self.assertEqual(self.request("/api/desktops", headers)[0].status, 403)
        self.assertEqual(self.request("/core/../../multiview.py", {"Cookie": self.cookie})[0].status, 404)

    def test_live_websockets_route_to_independent_targets(self):
        import websocket
        listeners = []
        for label in (b"FIRST", b"SECOND"):
            listener = socket.socket()
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            listeners.append(listener)
            self.addCleanup(listener.close)
            def serve(sock=listener, prefix=label):
                conn, _ = sock.accept()
                with conn:
                    conn.sendall(prefix)
                    data = conn.recv(128)
                    conn.sendall(prefix + data)
            threading.Thread(target=serve, daemon=True).start()
        self.server.set_entries([{"id": str(i), "host": "127.0.0.1", "port": item.getsockname()[1]} for i, item in enumerate(listeners)])
        clients = []
        for i in range(2):
            client = websocket.create_connection(f"ws://127.0.0.1:{self.server.port}/ws?id={i}",
                                                 cookie=self.cookie, timeout=3)
            clients.append(client)
            self.addCleanup(client.close)
        self.assertEqual(clients[0].recv(), b"FIRST")
        self.assertEqual(clients[1].recv(), b"SECOND")
        clients[1].send_binary(b"-b")
        clients[0].send_binary(b"-a")
        self.assertEqual(clients[0].recv(), b"FIRST-a")
        self.assertEqual(clients[1].recv(), b"SECOND-b")
        rejected = websocket.WebSocket()
        self.addCleanup(rejected.close)
        with self.assertRaises(websocket.WebSocketBadStatusException):
            rejected.connect(f"ws://127.0.0.1:{self.server.port}/ws?id=not-granted", cookie=self.cookie, timeout=3)

    def test_catalog_refresh_preserves_stream_but_revocation_closes_it(self):
        import websocket
        listener = socket.socket()
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        self.addCleanup(listener.close)
        def echo():
            connection, _ = listener.accept()
            with connection:
                while data := connection.recv(128):
                    connection.sendall(data)
        threading.Thread(target=echo, daemon=True).start()
        entries = [{"id": "live", "port": listener.getsockname()[1]}]
        self.server.set_entries(entries)
        client = websocket.create_connection(f"ws://127.0.0.1:{self.server.port}/ws?id=live",
                                             cookie=self.cookie, timeout=3)
        self.addCleanup(client.close)
        self.addCleanup(client.sock.close)
        client.send_binary(b"before")
        self.assertEqual(client.recv(), b"before")
        self.server.set_entries(entries)
        client.send_binary(b"after")
        self.assertEqual(client.recv(), b"after")
        self.server.set_entries([])
        self.assertEqual(client.recv(), "")

    def test_windows_socket_shutdown_produces_websocket_close_frame(self):
        import websocket
        from websockify.websocketproxy import ProxyRequestHandler
        listener = socket.socket()
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        self.addCleanup(listener.close)
        self.server.set_entries([{"id": "win", "port": listener.getsockname()[1]}])
        # WSAESHUTDOWN is raised by recv() on Windows after target.shutdown().
        with patch.object(ProxyRequestHandler, "do_proxy", side_effect=BrokenPipeError(10058, "socket shut down")):
            client = websocket.create_connection(f"ws://127.0.0.1:{self.server.port}/ws?id=win",
                                                 cookie=self.cookie, timeout=3)
            self.addCleanup(client.close)
            self.addCleanup(client.sock.close)
            self.assertEqual(client.recv(), "")

    def test_loopback_start_does_not_perform_reverse_dns(self):
        other = MultiViewServer([], web_assets=self.server.web_assets)
        self.addCleanup(other.stop)
        with patch("socket.getfqdn", side_effect=AssertionError("Loopback viewer must not resolve DNS")):
            url = other.start()
        self.assertTrue(url.startswith("http://127.0.0.1:"))
        self.assertEqual(other._httpd.server_name, "localhost")
        self.assertEqual(other._httpd.server_port, other.port)

    def test_cli_readiness_first_line_remains_json_with_noisy_dependency(self):
        import subprocess
        server_dir = str(Path(__file__).resolve().parents[1] / "integrations/rpa-mcp")
        source = """import sys, time, faulthandler
sys.path.insert(0, sys.argv.pop(1))
import multiview
original_start = multiview.MultiViewServer.start
original_stop = multiview.MultiViewServer.stop
def noisy_start(self):
    print("WARNING: no 'resource' module, daemonizing is disabled")
    started = time.monotonic()
    print("[multiview-test] start entered", file=sys.stderr, flush=True)
    faulthandler.dump_traceback_later(10, repeat=True, file=sys.stderr)
    try:
        result = original_start(self)
        print(f"[multiview-test] start returned after {time.monotonic()-started:.3f}s", file=sys.stderr, flush=True)
        return result
    finally:
        faulthandler.cancel_dump_traceback_later()
def measured_stop(self):
    started = time.monotonic()
    print("[multiview-test] stop entered", file=sys.stderr, flush=True)
    faulthandler.dump_traceback_later(10, repeat=True, file=sys.stderr)
    try:
        original_stop(self)
        print(f"[multiview-test] stop returned after {time.monotonic()-started:.3f}s", file=sys.stderr, flush=True)
    finally:
        faulthandler.cancel_dump_traceback_later()
multiview.MultiViewServer.start = noisy_start
multiview.MultiViewServer.stop = measured_stop
raise SystemExit(multiview.main())
"""
        try:
            result = subprocess.run([sys.executable, "-c", source, server_dir, "--catalog-stdin"],
                                    input="[]\n", text=True, capture_output=True, timeout=15)
        except subprocess.TimeoutExpired as exc:
            diagnostic = exc.stderr.decode("utf-8", "replace") if isinstance(exc.stderr, bytes) else exc.stderr
            self.fail(f"Multi-view startup/EOF shutdown exceeded 15 seconds. Child trace:\n{diagnostic}")
        # Keep stage timings and delayed stacks visible on slower hosted runners.
        print(result.stderr, file=sys.stderr, end="")
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = result.stdout.splitlines()
        self.assertEqual(len(lines), 1, result.stdout)
        ready = json.loads(lines[0])
        self.assertTrue(ready["url"].startswith("http://127.0.0.1:"))
        self.assertGreater(ready["port"], 0)
        self.assertIn("daemonizing is disabled", result.stderr)

    def test_control_uses_only_selected_descriptor(self):
        self.server.set_entries([{"id": "one", "control_url": "http://127.0.0.1:1234/control/private"}])
        response = unittest.mock.MagicMock()
        response.__enter__.return_value.read.return_value = b'{"replaying":true,"recording":false,"vkbd_pause":{"paused":true},"cua_handover":null}'
        opener = unittest.mock.Mock()
        opener.open.return_value = response
        with patch("multiview.urllib.request.build_opener", return_value=opener):
            state = self.server.control("one")
            self.assertTrue(state["replaying"])
            self.assertTrue(state["paused"])
            self.assertFalse(state["handover"])
            self.assertEqual(opener.open.call_args.args[0].full_url, "http://127.0.0.1:1234/control/private/api/state")
        with self.assertRaises(KeyError):
            self.server.control("not-granted", "abort")




"""Desktop workspace ownership and multi-view catalog regression checks."""
import importlib.util
import json
import queue
from types import ModuleType
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "desktop"))
sys.path.insert(0, str(ROOT / "integrations/rpa-mcp"))
import runtime
if importlib.util.find_spec("tkinter") is None:
    tk_stub = ModuleType("tkinter")
    for name in ("filedialog", "messagebox", "simpledialog", "ttk"):
        setattr(tk_stub, name, Mock())
    sys.modules["tkinter"] = tk_stub
import welcome


class Variable:
    def __init__(self, value=""):
        self.value = value
    def get(self):
        return self.value
    def set(self, value):
        self.value = value


class DesktopMultiView(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.first, self.second = self.root / "first", self.root / "second"
        for index, folder in enumerate((self.first, self.second)):
            runtime.write(folder / "config/desktop.json", {"host": "127.0.0.1", "vnc_port": 5901 + index})
        self.profile = {"workspace": str(self.first), "workspaces": [str(self.first), str(self.second)]}

    def shell(self):
        app = welcome.Welcome.__new__(welcome.Welcome)
        app.workspace = self.first
        app.config = runtime.settings(self.first)
        app.recorders = {}
        app.session_passwords = {}
        app.http_server = None
        app.busy = False
        app.host = Variable("127.0.0.1")
        app.vnc_port = Variable("5901")
        app.vnc_password = Variable("first-password")
        app.status = Variable()
        app.next_step = Variable()
        app.target_checked = None
        app.checked_desktops = {}
        app.diag_status = Variable()
        app.diag_rows = Mock()
        app.diag_rows.winfo_children.return_value = []
        app.notebook = Mock()
        app.notebook.select.return_value = "home"
        app.pages = [str(i) for i in range(9)]
        app.collections = []
        app.save = Mock()
        app.require_ready = Mock()
        return app

    def test_catalog_has_stable_workspace_ids_and_separate_targets_without_secrets(self):
        from broker import workspace_id
        entries = runtime.desktop_entries(self.profile)
        self.assertEqual([e["port"] for e in entries], [5901, 5902])
        self.assertEqual([e["number"] for e in entries], [1, 2])
        self.assertEqual(entries[0]["id"], workspace_id(self.first))
        self.assertNotEqual(entries[0]["id"], entries[1]["id"])
        self.assertTrue(all("password" not in item for item in entries))

    def test_switching_workspace_retains_active_recorder_and_password_ownership(self):
        app = self.shell()
        active = Mock()
        active.poll.return_value = None
        app.recorders[runtime.workspace_identifier(self.first)] = active
        def populate():
            app.host.set(app.config["host"])
            app.vnc_port.set(str(app.config["vnc_port"]))
            app.vnc_password.set("")
            app.remember_password()  # The picker refresh runs during real populate.
        app.populate = populate
        with patch.object(welcome, "select"):
            app.select_workspace(self.second)
            self.assertEqual(app.vnc_password.get(), "")
            self.assertIsNone(app.recorder)
            app.vnc_password.set("second-password")
            app.select_workspace(self.first)
        self.assertIs(app.recorder, active)
        self.assertEqual(app.vnc_password.get(), "first-password")
        active.terminate.assert_not_called()
        active.stdin.close.assert_not_called()

    def test_each_workspace_owns_its_recorder_and_open_reuses_only_that_process(self):
        app = self.shell()
        first_process, second_process = Mock(), Mock()
        for process in (first_process, second_process):
            process.poll.return_value = None
        with patch.object(welcome.subprocess, "Popen", side_effect=[first_process, second_process]) as spawn:
            app.open_recorder("web")
            app.workspace = self.second
            app.config = runtime.settings(self.second)
            app.host.set("127.0.0.1")
            app.vnc_port.set("5902")
            app.vnc_password.set("second-password")
            app.open_recorder("web")
            app.workspace = self.first
            app.config = runtime.settings(self.first)
            app.host.set("127.0.0.1")
            app.vnc_port.set("5901")
            app.vnc_password.set("first-password")
            app.open_recorder("gui")
        self.assertEqual(spawn.call_count, 2)
        self.assertEqual(len(app.recorders), 2)
        self.assertEqual(first_process.stdin.write.call_count, 2)
        self.assertEqual(second_process.stdin.write.call_count, 1)
        self.assertIn("first-password", first_process.stdin.write.call_args.args[0])
        self.assertNotIn("first-password", second_process.stdin.write.call_args.args[0])
        for call in spawn.call_args_list:
            self.assertNotIn("password", str(call.args[0]))
            self.assertEqual(call.kwargs["env"]["PYTHONIOENCODING"], "utf-8")

    def test_multiview_uses_workspace_python_and_updates_catalog_over_stdin(self):
        app = self.shell()
        app.desktop_snapshot = runtime.desktop_entries(self.profile)
        app.multiview = None
        app.events = queue.Queue()
        interpreter = runtime.python(self.first)
        interpreter.parent.mkdir(parents=True)
        interpreter.touch()
        (self.first / ".venv/.rpa-ready.json").write_text("{}")
        process = Mock()
        process.poll.return_value = None
        process.stdout.readline.return_value = json.dumps({"url": "http://127.0.0.1:1234/#private"})
        with patch.object(welcome.subprocess, "Popen", return_value=process) as spawn, \
                patch.object(welcome.threading, "Thread") as thread:
            app.open_multiview()
            thread.call_args.kwargs["target"]()
            app.desktop_snapshot.append({"id": "third", "path": str(self.root / "third"), "host": "127.0.0.1", "port": 5903})
            app.send_multiview_entries()
        self.assertEqual(spawn.call_args.args[0][0], interpreter)
        self.assertIn("--catalog-stdin", spawn.call_args.args[0])
        self.assertNotIn("first-password", str(spawn.call_args.args[0]))
        first = json.loads(process.stdin.write.call_args_list[0].args[0])
        latest = json.loads(process.stdin.write.call_args_list[-1].args[0])
        self.assertEqual(first[0]["password"], "first-password")
        self.assertEqual(len(latest), 3)
        self.assertEqual(app.events.get()[0], "multiview_ready")

    def test_multiview_failed_handshake_stops_process_and_allows_retry(self):
        app = self.shell()
        app.desktop_snapshot = runtime.desktop_entries(self.profile)
        app.multiview = None
        app.events = queue.Queue()
        app.root = Mock()
        app.gateway = None
        interpreter = runtime.python(self.first)
        interpreter.parent.mkdir(parents=True)
        interpreter.touch()
        (self.first / ".venv/.rpa-ready.json").write_text("{}")
        failed, retry = Mock(), Mock()
        failed.poll.return_value = retry.poll.return_value = None
        failed.stdout.readline.return_value = "Warning: optional module unavailable\n"
        retry.stdout.readline.return_value = json.dumps({"url": "http://127.0.0.1:1234/#private"})
        with patch.object(welcome.subprocess, "Popen", side_effect=[failed, retry]) as spawn, \
                patch.object(welcome.threading, "Thread") as thread:
            app.open_multiview()
            thread.call_args.kwargs["target"]()
            failed.terminate.assert_called_once()
            failed.stdin.close.assert_called_once()
            failed.stdout.close.assert_called_once()
            app.poll()
            self.assertIsNone(app.multiview)
            self.assertEqual(app.multiview_url, "")
            app.open_multiview()
            self.assertIs(app.multiview, retry)
            self.assertEqual(spawn.call_count, 2)
            flags = welcome.subprocess.CREATE_NO_WINDOW if welcome.os.name == "nt" else 0
            self.assertEqual(spawn.call_args.kwargs["creationflags"], flags)
            # An old startup failure must not clear a newer service.
            app.events.put(("multiview_error", (failed, "old failure")))
            app.poll()
            self.assertIs(app.multiview, retry)

    def test_blank_current_password_allows_managed_lookup_after_restart(self):
        app = self.shell()
        app.vnc_password.set("")
        app.desktop_refreshing = False
        app.root = Mock()
        app.events = queue.Queue()
        profile = self.root / "profile.json"
        runtime.write(profile, self.profile)
        runtime.write(self.first / "config/sandbox.json", {"status": "running"})
        with patch.object(welcome, "PROFILE", profile), \
                patch.object(welcome.threading, "Thread") as thread, \
                patch.object(welcome, "vnc_banner", side_effect=OSError):
            app.refresh_desktops(schedule=False)
            thread.call_args.kwargs["target"]()
        kind, entries = app.events.get()
        self.assertEqual(kind, "desktops")
        self.assertTrue(all("password" not in entry for entry in entries))
        viewer = MultiViewServer(entries)
        connection = {"host": "127.0.0.1", "port": 5901, "password": "managed-secret"}
        with patch("sandbox_runtime.connection_info", return_value=connection) as lookup:
            self.assertEqual(viewer.password(entries[0]["id"]), "managed-secret")
        lookup.assert_called_once_with(str(self.first.resolve()))
        # Clicking Open before the next refresh must also remove a stale override.
        app.desktop_snapshot = entries
        app.desktop_snapshot[0]["password"] = "stale-secret"
        app.multiview = Mock()
        app.multiview.poll.return_value = None
        app.multiview_url = ""
        app.open_multiview()
        sent = json.loads(app.multiview.stdin.write.call_args.args[0])
        self.assertNotIn("password", sent[0])

    def test_shared_ready_environment_keeps_workspace_data_and_avoids_install(self):
        interpreter = runtime.python(self.first)
        interpreter.parent.mkdir(parents=True)
        interpreter.touch()
        (self.first / ".venv/.rpa-ready.json").write_text("{}")
        config = runtime.settings(self.second)
        config["environment_workspace"] = str(self.first)
        runtime.write(self.second / "config/desktop.json", config)
        self.assertEqual(runtime.python(self.second), interpreter)
        self.assertTrue(runtime.environment_ready(self.second))
        env = runtime.environment(self.second, config)
        self.assertEqual(Path(env["VIRTUAL_ENV"]).resolve(), (self.first / ".venv").resolve())
        self.assertEqual(env["RPA_WORKSPACE"], str(self.second))
        self.assertEqual(env["RPA_RECORDINGS_DIR"], str(self.second / "recordings"))
        self.assertEqual(env["RPA_VNC_PORT"], "5902")
        with patch.object(welcome.subprocess, "run") as run:
            welcome.install(self.second, config, Mock())
        run.assert_not_called()
        self.assertFalse((self.second / ".venv").exists())

    def test_environment_reuse_rejects_cycles_and_unready_owner(self):
        runtime.write(self.second / "config/desktop.json", {"environment_workspace": str(self.first)})
        self.assertFalse(runtime.environment_ready(self.second))
        with self.assertRaisesRegex(ValueError, "not ready"):
            welcome.install(self.second, runtime.settings(self.second), Mock())
        runtime.write(self.first / "config/desktop.json", {"environment_workspace": str(self.second)})
        with self.assertRaisesRegex(ValueError, "cycle"):
            runtime.environment_workspace(self.second)

    def test_save_preserves_explicit_environment_owner(self):
        app = self.shell()
        app.config["environment_workspace"] = str(self.second)
        app.port = Variable("8765")
        app.recordings = Variable(str(self.first / "recordings"))
        app.engine = Variable("Podman Desktop")
        app.graphics = Variable("CPU")
        app.gateway = None
        profile = self.root / "profile.json"
        with patch.object(welcome, "PROFILE", profile), patch.object(runtime, "PROFILE", profile):
            welcome.Welcome.save(app)
        config = runtime.read(self.first / "config/desktop.json", {})
        self.assertEqual(config["environment_workspace"], str(self.second))
        self.assertEqual(config["recordings"], str(self.first / "recordings"))




"""Private endpoint handoff between the desktop launcher and its recorder."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock
from test_recorder_logging import recorder


class RecorderEndpoint(unittest.TestCase):
    def test_private_atomic_handoff_and_owned_cleanup(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "config" / "recorder-endpoint.json"
            gui = Mock(base_dir=folder)
            gui.var_host.get.return_value = "127.0.0.1"
            gui.var_port.get.return_value = "5901"
            gui.web_server.browser_url.return_value = "http://127.0.0.1:6081/session/private"
            gui.web_server.control_url.return_value = "http://127.0.0.1:6081/control/private"
            recorder._write_desktop_endpoint(path, gui)
            data = json.loads(path.read_text())
            self.assertEqual(data["pid"], os.getpid())
            self.assertEqual(data["port"], 5901)
            self.assertNotIn("password", data)
            if os.name != "nt":
                self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(list(path.parent.iterdir()), [path])
            data["pid"] += 1
            path.write_text(json.dumps(data))
            recorder._remove_desktop_endpoint(path)
            self.assertTrue(path.exists(), "Do not remove another recorder's descriptor")
            recorder._write_desktop_endpoint(path, gui)
            recorder._remove_desktop_endpoint(path)
            self.assertFalse(path.exists())




if __name__ == "__main__":
    unittest.main()
