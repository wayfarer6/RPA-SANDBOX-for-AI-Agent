"""Real MCP subprocess and loopback HTTP/TLS tests; the engine mount is a fixture."""
import hashlib
import http.client
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import unittest

ROOT = Path(__file__).resolve().parents[1]
SERVER = Path(os.environ.get("RPA_TEST_SERVER", ROOT / "integrations/rpa-mcp/server.py")).resolve()
sys.path.insert(0, str(ROOT / "vps"))
from gateway import Gateway, Profile

TOOL = "rpa_sandbox_files"
INIT = {"protocolVersion": "2025-11-25", "capabilities": {},
        "clientInfo": {"name": "file-exchange-test", "version": "1"}}


def request(method, params=None):
    return {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}


def call(action, **kwargs):
    return request("tools/call", {"name": TOOL, "arguments": {"action": action, **kwargs}})


def payload(reply, error=False):
    result = reply["result"]
    assert result.get("isError", False) == error, reply
    return json.loads(result["content"][0]["text"])


def fixture(root):
    (root / "recordings").mkdir(exist_ok=True)
    (root / "config").mkdir()
    (root / "config/sandbox.json").write_text(json.dumps({"status": "running", "engine": "docker", "mode": "cpu",
                                                         "host": "127.0.0.1", "port": 5999}))
    directory = root / "sandbox/volumes/docker/cpu/home/RPA Exchange"
    directory.mkdir(parents=True)
    return directory


def names(response):
    return {tool["name"] for tool in response["result"]["tools"]}


@unittest.skipUnless(os.name == "posix", "Requires a POSIX managed volume")
class Exchange(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def stdio(self, root, **options):
        # Exercise the launched VSIX-style broker, not a mocked tool handler.
        env = {**os.environ, "TMPDIR": str(self.root), "RPA_WORKSPACE": str(root),
               "RPA_RECORDINGS_DIR": str(root / "recordings"), **options}
        process = subprocess.Popen([sys.executable, str(SERVER)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   text=True, env=env)
        def close():
            process.stdin.close()
            try:
                process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=8)
            process.stdout.close()
        self.addCleanup(close)
        def rpc(message):
            process.stdin.write(json.dumps(message) + "\n")
            process.stdin.flush()
            return json.loads(process.stdout.readline())
        return rpc

    def test_isolated_stdio_exchange_validates_path_size_and_overwrite(self):
        isolated_root = self.root / "isolated"
        isolated_root.mkdir(mode=0o700)
        transport = self.stdio(self.root, RPA_ISOLATED_ROOT=str(isolated_root))
        self.assertIn("serverInfo", transport(request("initialize", INIT))["result"])
        self.assertIn(TOOL, names(transport(request("tools/list"))))
        entry = payload(transport(request("tools/call", {"name": "rpa_sandbox_start", "arguments":
                           {"action": "allocate", "agent_name": "CLI fixture"}})))
        selected = isolated_root / "sandboxes" / entry["sandbox_id"]
        public = fixture(selected)
        def rpc(message):
            message["params"]["arguments"].update({k: entry[k] for k in ("sandbox_id", "sandbox_token")})
            return transport(message)
        self.assertEqual(payload(rpc(call("list")))["files"], [])
        src = 'class Hello { public static void main(String[] args) {System.out.println("Hello");} }\n'
        self.assertEqual(payload(rpc(call("upload", name="Hello.java", data=src)))["size"], len(src))
        self.assertEqual((public / "Hello.java").read_text(), src)
        self.assertEqual(payload(rpc(call("download", name="Hello.java")))["data"], src)
        self.assertIn("already exists", payload(rpc(call("upload", name="Hello.java", data="X")), True)["error"])
        for filename in ["../outside", "/etc/passwd", ".hidden", "x\\y"]:
            self.assertIn("file name", payload(rpc(call("download", name=filename)), True)["error"])
        (self.root / "outside").write_text("not in exchange")
        (public / "link").symlink_to(self.root / "outside")
        os.link(self.root / "outside", public / "hard")
        os.mkfifo(public / "fifo")
        for name in ["link", "hard", "fifo"]:
            payload(rpc(call("download", name=name)), True)
        self.assertEqual(len(payload(rpc(call("list")))["files"]), 1)
        self.assertEqual(payload(rpc(call("upload", name="바이너리 %.bin", encoding="base64", data="AP8=")))["size"], 2)
        self.assertEqual(payload(rpc(call("download", name="바이너리 %.bin", encoding="base64")))["data"], "AP8=")
        payload(rpc(call("download", name="바이너리 %.bin")), True)
        payload(rpc(call("upload", name="big", data="가" * 22000)), True)
        self.assertFalse((public / "big").exists())
        payload(rpc(call("download", name="Hello.java", workspace_id="other-workspace")), True)
        (selected / "config/sandbox.json").write_text('{"status":"stopped","engine":"docker","mode":"cpu"}')
        payload(rpc(call("list")), True)

    def test_vsix_style_local_stdio_broker_routes_file_calls(self):
        try:
            with socket.socket(socket.AF_UNIX):
                pass
        except PermissionError:
            self.skipTest("This test runner disallows the Unix socket required by the VSIX broker")
        fixture(self.root)
        rpc = self.stdio(self.root)
        self.assertIn("serverInfo", rpc(request("initialize", INIT))["result"])
        self.assertIn(TOOL, names(rpc(request("tools/list"))))
        self.assertEqual(payload(rpc(call("upload", name="local.txt", data="workspace")))["size"], 9)
        self.assertEqual(payload(rpc(call("download", name="local.txt")))["data"], "workspace")

    def http(self, use_tls=False, allow_files=True, allow_guest_dev=False):
        token = secrets.token_urlsafe(32)
        digest = hashlib.sha256(token.encode()).hexdigest()
        parent = self.root / "isolated"
        parent.mkdir(mode=0o700)
        profile = Profile.isolated(sys.executable, str(SERVER), parent, allow_files=allow_files, allow_guest_dev=allow_guest_dev)
        web = Gateway(0, set(), {"test": profile}, {digest: {"test"}}, temporary_parent=str(self.root))
        tls_client = None
        if use_tls:
            cert, key = self.root / "cert.pem", self.root / "key.pem"
            subprocess.run(["openssl", "req", "-x509", "-days", "1", "-newkey", "rsa:2048", "-nodes",
                            "-subj", "/CN=localhost", "-addext", "subjectAltName=IP:127.0.0.1",
                            "-keyout", str(key), "-out", str(cert)], check=True, capture_output=True)
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.load_cert_chain(cert, key)
            web.socket = ctx.wrap_socket(web.socket, server_side=True)
            tls_client = ssl.create_default_context(cafile=str(cert))
        thread = threading.Thread(target=web.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(web.server_close)
        self.addCleanup(web.shutdown)
        session = None
        def rpc(message, authenticated=True):
            nonlocal session
            conn = (http.client.HTTPSConnection("127.0.0.1", web.server_port, timeout=12, context=tls_client)
                    if use_tls else http.client.HTTPConnection("127.0.0.1", web.server_port, timeout=12))
            headers = {"Content-Type": "application/json"}
            if authenticated:
                headers["Authorization"] = "Bearer " + token
            if session:
                headers.update({"MCP-Session-Id": session, "MCP-Protocol-Version": INIT["protocolVersion"]})
            try:
                conn.request("POST", "/mcp/test", json.dumps(message).encode(), headers)
                reply = conn.getresponse()
                session = reply.getheader("MCP-Session-Id") or session
                return reply.status, json.loads(reply.read())
            finally:
                conn.close()
        return parent, rpc

    def roundtrip(self, use_tls):
        parent, rpc = self.http(use_tls=use_tls)
        self.assertEqual(rpc(request("initialize", INIT), authenticated=False)[0], 401)
        self.assertEqual(rpc(request("initialize", INIT))[0], 200)
        self.assertIn(TOOL, names(rpc(request("tools/list"))[1]))
        def allocate(agent):
            return payload(rpc(request("tools/call", {"name": "rpa_sandbox_start", "arguments":
                                                     {"action": "allocate", "agent_name": agent}}))[1])
        a, b = allocate("Agent A"), allocate("Agent B")
        auth = {k: a[k] for k in ("sandbox_id", "sandbox_token")}
        exchange = fixture(parent / "sandboxes" / a["sandbox_id"])
        fixture(parent / "sandboxes" / b["sandbox_id"])
        payload(rpc(call("upload", name="result.txt", data="안녕하세요", **auth))[1])
        self.assertEqual((exchange / "result.txt").read_text(), "안녕하세요")
        self.assertEqual(payload(rpc(call("download", name="result.txt", **auth))[1])["data"], "안녕하세요")
        forged = {"sandbox_id": a["sandbox_id"], "sandbox_token": b["sandbox_token"]}
        self.assertIn("credentials", payload(rpc(call("download", name="result.txt", **forged))[1], True)["error"])

    def test_http_isolated_exchange(self):
        self.roundtrip(False)

    @unittest.skipUnless(shutil.which("openssl"), "TLS fixture needs OpenSSL")
    def test_https_isolated_exchange(self):
        self.roundtrip(True)

    def test_http_files_disabled_by_default(self):
        _, rpc = self.http(allow_files=False)
        self.assertEqual(rpc(request("initialize", INIT))[0], 200)
        self.assertNotIn(TOOL, names(rpc(request("tools/list"))[1]))
        self.assertNotIn("rpa_sandbox_dev_run", names(rpc(request("tools/list"))[1]))

    def test_guest_development_opt_in_is_separate_and_token_scoped(self):
        _, rpc = self.http(allow_files=False, allow_guest_dev=True)
        self.assertEqual(rpc(request("initialize", INIT))[0], 200)
        listing = names(rpc(request("tools/list"))[1])
        self.assertIn("rpa_sandbox_dev_run", listing)
        self.assertNotIn(TOOL, listing)
        entry = payload(rpc(request("tools/call", {"name": "rpa_sandbox_start", "arguments":
                           {"action": "allocate", "agent_name": "Development fixture"}}))[1])
        arguments = {"action": "run_java_source", "sandbox_id": entry["sandbox_id"],
                     "sandbox_token": secrets.token_urlsafe(32)}
        message = request("tools/call", {"name": "rpa_sandbox_dev_run", "arguments": arguments})
        self.assertIn("credentials", payload(rpc(message)[1], True)["error"])
        arguments["sandbox_token"] = entry["sandbox_token"]
        self.assertIn("sandbox Java source", payload(rpc(message)[1], True)["error"])



if __name__ == "__main__":
    unittest.main()
