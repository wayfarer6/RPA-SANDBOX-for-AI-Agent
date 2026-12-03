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
        code, denied_headers, denied_body = req("GET", "/api/files/outside.txt", headers)
        self.assertEqual(code, 404)
        self.assertNotIn("Content-Disposition", denied_headers)
        self.assertNotIn(path.read_bytes(), denied_body)
        write_headers = {**headers, "Origin": f"http://127.0.0.1:{server.port}",
                         "Content-Type": "application/octet-stream", "X-RPA-CSRF": files["csrf"]}
        self.assertEqual(req("POST", "/api/files/local.txt", {**write_headers, "Origin": "https://other.invalid"}, b"no")[0], 403)
        self.assertEqual(req("POST", "/api/files/local.txt", write_headers, b"upload")[0], 201)
        self.assertEqual((exchange / "local.txt").read_bytes(), b"upload")
        self.assertEqual(req("POST", "/api/files/local.txt", write_headers, b"overwrite")[0], 409)
        write_json(path, {**state, "status": "stopped"})
        self.assertEqual(req("GET", route, headers)[0], 409)


    def test_extension_recording_and_console_bind_only_matching_managed_target(self):
        from record import RecordingSession

        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            state = workspace / "config/sandbox.json"
            target = ("127.0.0.1", 15900)
            write_json(state, dict(status="running", engine="podman", mode="cpu",
                                   host=target[0], port=target[1]))
            recordings = workspace / "recordings"
            recordings.mkdir()
            exchange = workspace / "sandbox/volumes/podman/cpu/home/RPA Exchange"
            exchange.mkdir(parents=True)
            (exchange / "output.txt").write_bytes(b"recorded guest output")
            for mode, port, bound in (("record", target[1], True), ("console", target[1], True),
                                      ("record", target[1] + 1, False)):
                with self.subTest(mode=mode, port=port):
                    with patch.dict(os.environ, {"RPA_WORKSPACE": str(workspace)}):
                        session = RecordingSession(dict(directory=str(recordings), host=target[0],
                                                        port=port, mode=mode, metadata={}))
                    try:
                        server = session.toolbar.web_server
                        if mode == "record":
                            self.assertEqual(server.web_target, ("127.0.0.1", session.port))
                            self.assertNotEqual(server.web_target, target)
                        self.assertEqual(bool(server.file_binding), bound)
                        conn = HTTPConnection("127.0.0.1", server.port, timeout=5)
                        try:
                            path = f"/session/{server.web_token}"
                            conn.request("GET", path)
                            response = conn.getresponse()
                            self.assertEqual(response.status, 303)
                            cookie = response.getheader("Set-Cookie").split(";", 1)[0]
                            response.read()
                            conn.request("GET", "/api/files/output.txt", headers={
                                "Cookie": cookie, "X-RPA-File-Transfer": "1",
                            })
                            response = conn.getresponse()
                            read = response.read()
                            self.assertEqual(response.status, 200 if bound else 403)
                            if bound:
                                self.assertEqual(read, b"recorded guest output")
                        finally:
                            conn.close()
                    finally:
                        session.close()
