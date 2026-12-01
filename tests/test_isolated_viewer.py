"""Capability lifetime and HTTP permissions for the opt-in local viewer."""
from concurrent.futures import ThreadPoolExecutor
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
from http.client import HTTPConnection
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "integrations/rpa-mcp"), str(ROOT / "sample-rpa")]
import isolated
import isolated_viewer as viewer
from sandbox_runtime import write_json


class ViewerTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.service = isolated.Isolated({"RPA_ISOLATED_ROOT": str(self.root), "RPA_VIEWER_PORT": "16080"}, "test")
        self.addCleanup(self.service.close)
        self.virtual = []
        self.service.forward = Mock(return_value=isolated.tool_result({"status": "running"}))
        for label in ("first", "second"):
            payload = json.loads(self.service.create(label)["result"]["content"][0]["text"])
            workspace = self.service.workspaces / payload["sandbox_id"]
            self.virtual.append(({key: payload[key] for key in isolated.AUTH}, workspace))
            write_json(workspace / "config/sandbox.json", {"status": "running"})

    def request(self, pair, **extra):
        result = self.service.dispatch({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                        "params": {"name": "rpa_sandbox_status", "arguments": {**pair, **extra}}})["result"]
        return json.loads(result["content"][0]["text"]), result["isError"]

    def test_opt_in_and_token_scope(self):
        first, second = [item[0] for item in self.virtual]
        self.assertNotIn("open_viewer", isolated.definitions()["rpa_sandbox_status"]["inputSchema"]["properties"])
        self.assertIn("open_viewer", self.service.defs["rpa_sandbox_status"]["inputSchema"]["properties"])
        for args in ({"open_viewer": "true"}, {"open_viewer": True, "sandbox_token": second["sandbox_token"]}):
            bad, failed = self.request(first, **args)
            self.assertTrue(failed)
            self.assertNotIn("viewer_url", bad)
        normal, failed = self.request(first)
        self.assertFalse(failed)
        self.assertTrue(normal["viewer_available"])
        self.assertNotIn("viewer_url", normal)
        payload, failed = self.request(first, open_viewer=True)
        self.assertFalse(failed)
        self.assertNotIn(first["sandbox_token"], payload["viewer_url"])
        self.assertEqual(self.service.forward.call_args.args[2]["params"]["arguments"], {})
        link = payload["viewer_url"].split("#")[1]
        with ThreadPoolExecutor(2) as pool:
            replies = list(pool.map(self.service.grants.consume, [link, link]))
        self.assertEqual([pair[0] for pair in replies if pair], [self.virtual[0][1]])

    def test_expires_and_cannot_survive_restarting_the_workspace(self):
        _, workspace = self.virtual[0]
        one = self.service.grants.issue(workspace)
        with patch.object(viewer.time, "time", return_value=time.time() + 61):
            self.assertIsNone(self.service.grants.consume(one))
        two = self.service.grants.issue(workspace)
        write_json(workspace / "config/sandbox.json", {"status": "stopped"})
        write_json(workspace / "config/sandbox.json", {"status": "running"})
        self.assertIsNone(self.service.grants.consume(two))

    @unittest.skipUnless(importlib.util.find_spec("websockify"), "viewer dependency not installed")
    def test_http_sessions_are_distinct_and_require_origin_and_cookie(self):
        assets = self.root / "assets"
        (assets / "core").mkdir(parents=True)
        (assets / "core/rfb.js").write_text("/* test */")
        server = viewer.serve(self.root, 0, web_assets=assets, resolve=lambda path: {
            "host": "127.0.0.1", "port": 5900, "password": path.name,
        })
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)

        def http(method, path, headers=None, body=None):
            conn = HTTPConnection("127.0.0.1", server.server_port, timeout=4)
            conn.request(method, path, headers=headers or {}, body=body)
            response = conn.getresponse()
            result = response.status, dict(response.getheaders()), response.read()
            conn.close()
            return result

        origin = {"Origin": f"http://127.0.0.1:{server.server_port}"}
        sessions = []
        for _, workspace in self.virtual:
            link = self.service.grants.issue(workspace)
            self.assertEqual(http("POST", "/redeem", {"Origin": "http://different.invalid"}, link)[0], 403)
            code, headers, body = http("POST", "/redeem", origin, link)
            self.assertEqual(code, 200)
            path, cookie = json.loads(body)["url"], headers["Set-Cookie"].split(";")[0]
            self.assertEqual(http("POST", "/redeem", origin, link)[0], 403)
            self.assertEqual(http("GET", path + "credentials")[0], 403)
            out = http("GET", path + "credentials", {"Cookie": cookie})
            self.assertEqual(json.loads(out[2])["password"], workspace.name)
            sessions.append((path, cookie))
        self.assertEqual(http("GET", sessions[1][0] + "credentials", {"Cookie": sessions[0][1]})[0], 403)
        write_json(self.virtual[0][1] / "config/sandbox.json", {"status": "stopped"})
        self.assertEqual(http("GET", sessions[0][0], {"Cookie": sessions[0][1]})[0], 403)
        self.assertEqual(http("GET", sessions[1][0], {"Cookie": sessions[1][1]})[0], 200)
