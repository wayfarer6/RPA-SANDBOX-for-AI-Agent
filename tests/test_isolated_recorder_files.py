"""Recorder sidebar remains authenticated and bound to its managed desktop."""
import importlib
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "integrations/rpa-mcp"), str(ROOT / "sample-rpa")]
from sandbox_runtime import write_json


@unittest.skipUnless(os.name == 'posix' and importlib.util.find_spec("novnc")
                     and importlib.util.find_spec("websockify"), "managed noVNC unavailable")
class RecorderFilesTest(unittest.TestCase):
    def test_same_sidebar_and_guest_created_download(self):
        from novnc import server_path

        recorder = importlib.import_module("gui_recorder-v7")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        workspace = Path(tmp.name)
        path = workspace / "config/sandbox.json"
        target = ("127.0.0.1", 15900)
        state = dict(status="running", engine="podman", mode="cpu", host=target[0], port=target[1])
        write_json(path, state)
        exchange = workspace / "sandbox/volumes/podman/cpu/home/RPA Exchange"
        exchange.mkdir(parents=True)
        name = "report [e\u0301] + 20%.txt"
        data = b"produced inside the sandbox"
        (exchange / name).write_bytes(data)
        (exchange / "outside.txt").symlink_to(path)
        with patch.dict(os.environ, {"RPA_WORKSPACE": str(workspace)}):
            server = recorder.RpaWebServer(SimpleNamespace(is_recording=False), listen_port=0,
                                           web_assets=server_path, web_target=target, web_token="file-test")
        self.addCleanup(server.stop)
        server.start()

        def req(method, path, headers=None, body=None):
            conn = HTTPConnection("127.0.0.1", server.port, timeout=5)
            try:
                conn.request(method, path, body, headers or {})
                result = conn.getresponse()
                return result.status, dict(result.getheaders()), result.read()
            finally:
                conn.close()

        self.assertEqual(req("GET", "/api/files", {"X-RPA-File-Transfer": "1"})[0], 403)
        code, headers, _ = req("GET", "/session/file-test")
        self.assertEqual(code, 303)
        cookie = {"Cookie": headers["Set-Cookie"].split(";")[0]}
        code, _, html = req("GET", "/", cookie)
        self.assertEqual(code, 200)
        for expected in (b'id="sidebar"', b'id="rpa-files"', b'id="btnStopRec"', b'id="btnReplayPause"'):
            self.assertIn(expected, html)
        self.assertEqual(req("GET", "/rpa-file-exchange.js", cookie)[0], 200)
        headers = {**cookie, "X-RPA-File-Transfer": "1"}
        code, _, body = req("GET", "/api/files", headers)
        self.assertEqual(code, 200)
        files = json.loads(body)
        shown_name = files["files"][0]["name"]
        self.assertEqual(shown_name, name)
        route = "/api/files/" + quote(shown_name, safe="")
        code, reply_headers, body = req("GET", route, headers)
        self.assertEqual((code, body), (200, data))
        self.assertIn("attachment", reply_headers["Content-Disposition"])
        nav = {**cookie, "Sec-Fetch-Site": "same-origin"}
        self.assertEqual(req("GET", route + "?download=wrong", nav)[0], 403)
        self.assertEqual(req("GET", route + "?download=" + files["csrf"], nav)[2], data)
        self.assertEqual(req("GET", "/api/files/outside.txt", headers)[0], 403)
        write_headers = {**headers, "Origin": f"http://127.0.0.1:{server.port}",
                         "Content-Type": "application/octet-stream", "X-RPA-CSRF": files["csrf"]}
        self.assertEqual(req("POST", "/api/files/local.txt", {**write_headers, "Origin": "https://other.invalid"}, b"no")[0], 403)
        self.assertEqual(req("POST", "/api/files/local.txt", write_headers, b"upload")[0], 201)
        self.assertEqual((exchange / "local.txt").read_bytes(), b"upload")
        self.assertEqual(req("POST", "/api/files/local.txt", write_headers, b"overwrite")[0], 409)
        write_json(path, {**state, "status": "stopped"})
        self.assertEqual(req("GET", route, headers)[0], 409)
