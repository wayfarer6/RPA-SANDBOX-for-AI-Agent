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


if __name__ == "__main__":
    unittest.main()
