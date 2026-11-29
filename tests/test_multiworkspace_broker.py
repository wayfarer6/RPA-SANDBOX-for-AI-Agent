"""Integration checks for a staged MCP bundle; no VNC or containers are used.

Run with a Python environment containing the project's OCR dependencies:
  .venv/bin/python tests/test_multiworkspace_broker.py --package-dir /tmp/rpa-bundle
"""
import argparse
import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import tempfile
import threading
import time
import unittest


class Client:
    def __init__(self, python, server, entries, root):
        env = dict(os.environ, RPA_WORKSPACES=json.dumps(entries),
                   RPA_WORKSPACE_ROOT=str(root), PYTHONDONTWRITEBYTECODE="1")
        env.pop("RPA_WORKSPACE", None)
        self.process = subprocess.Popen(
            [python, str(server)], env=env, stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1)
        self.replies = queue.Queue()
        self.pending = {}
        self.sequence = 0
        self.reader = threading.Thread(target=self._read, daemon=True)
        self.reader.start()

    def _read(self):
        for line in self.process.stdout:
            self.replies.put(json.loads(line))

    def send(self, method, params):
        self.sequence += 1
        self.process.stdin.write(json.dumps({"jsonrpc": "2.0", "id": self.sequence,
                                             "method": method, "params": params}) + "\n")
        self.process.stdin.flush()
        return self.sequence

    def receive(self, identifier, timeout=120):
        deadline = time.monotonic() + timeout
        while identifier not in self.pending:
            reply = self.replies.get(timeout=max(.01, deadline - time.monotonic()))
            self.pending[reply["id"]] = reply
        return self.pending.pop(identifier)

    def request(self, method, params, timeout=120):
        return self.receive(self.send(method, params), timeout)

    def tool(self, name, arguments=None):
        return self.request("tools/call", {"name": name, "arguments": arguments or {}})

    def close(self):
        self.process.stdin.close()
        try:
            self.process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.process.terminate()
            self.process.wait(timeout=5)
        self.reader.join(timeout=2)
        stderr = self.process.stderr.read()
        self.process.stdout.close()
        self.process.stderr.close()
        if self.process.returncode:
            raise AssertionError(f"MCP adapter exited {self.process.returncode}: {stderr}")


def tool_data(reply):
    if "result" not in reply or reply["result"].get("isError"):
        raise AssertionError(reply)
    return json.loads(reply["result"]["content"][0]["text"])


class BrokerIntegration(unittest.TestCase):
    def test_sessions_grants_routing_and_protocol(self):
        with tempfile.TemporaryDirectory(prefix="rpa-broker-test-") as directory:
            root = Path(directory).resolve()
            workspaces = [root / "one", root / "two"]
            for path in workspaces:
                path.mkdir()
            entries = [{"path": str(path), "python": OPTIONS.python} for path in workspaces]
            a = Client(OPTIONS.python, SERVER, entries, root / "children")
            b = Client(OPTIONS.python, SERVER, entries[:1], root / "children")
            try:
                for client in (a, b):
                    reply = client.request("initialize", {
                        "protocolVersion": "2025-11-25", "capabilities": {},
                        "clientInfo": {"name": "broker-integration", "version": "1"}})
                    self.assertIn("result", reply)
                first = tool_data(a.tool("rpa_workspace_list"))
                second = tool_data(b.tool("rpa_workspace_list"))
                self.assertEqual(first["broker_pid"], second["broker_pid"])
                one, two = [item["workspace_id"] for item in first["workspaces"]]
                tool_data(a.tool("rpa_workspace_attach", {"workspace_id": two}))
                self.assertEqual(tool_data(b.tool("rpa_workspace_list"))["attached"], one)
                for name in ("rpa_workspace_attach", "rpa_workspace_status"):
                    self.assertTrue(b.tool(name, {"workspace_id": two})["result"]["isError"])

                # Send both requests before receiving either response.
                ids = [a.send("tools/call", {"name": "rpa_workspace_status",
                                            "arguments": {"workspace_id": key}}) for key in (one, two)]
                statuses = [tool_data(a.receive(identifier)) for identifier in ids]
                self.assertNotEqual(statuses[0]["pid"], statuses[1]["pid"])
                self.assertEqual([item["workspace"] for item in statuses], list(map(str, workspaces)))
                self.assertEqual(tool_data(b.tool("rpa_workspace_status"))["pid"], statuses[0]["pid"])
                self.assertEqual(tool_data(a.tool("rpa_workspace_status"))["pid"], statuses[1]["pid"])
                tool_data(a.tool("rpa_workspace_detach"))
                self.assertTrue(a.tool("rpa_workspace_status")["result"]["isError"])
                self.assertEqual(tool_data(b.tool("rpa_workspace_list"))["attached"], one)

                child = tool_data(a.tool("rpa_workspace_create", {"name": "owned"}))
                self.assertTrue(b.tool("rpa_workspace_create", {"name": "owned"})["result"]["isError"])
                self.assertTrue(b.tool("rpa_workspace_status", {
                    "workspace_id": child["workspace_id"]})["result"]["isError"])
                protocol = "io.modelcontextprotocol/protocolVersion"
                meta = {protocol: "2026-07-28", "io.modelcontextprotocol/clientCapabilities": {}}
                bad = a.request("tools/list", {"_meta": {protocol: "2026-07-28"}})
                self.assertEqual(bad["error"]["code"], -32602)
                good = a.request("tools/list", {"_meta": meta})
                self.assertEqual(good["result"]["resultType"], "complete")
                self.assertIn("io.modelcontextprotocol/serverInfo", good["result"]["_meta"])
                for malformed in (None, [], ["x"], "bad"):
                    with self.subTest(params=malformed):
                        reply = a.request("tools/list", malformed, timeout=5)
                        self.assertEqual(reply["error"]["code"], -32602)
                        self.assertIn("result", a.request("ping", {}, timeout=5))
            finally:
                try:
                    a.close()
                finally:
                    b.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package-dir", default=os.environ.get("RPA_TEST_PACKAGE_DIR"),
                        help="Staged bundle containing server/server.py")
    parser.add_argument("--python", default=os.environ.get("RPA_TEST_PYTHON", sys.executable),
                        help="Interpreter with OCR dependencies")
    OPTIONS = parser.parse_args()
    if not OPTIONS.package_dir:
        parser.error("--package-dir or RPA_TEST_PACKAGE_DIR is required")
    OPTIONS.python = str(Path(OPTIONS.python).absolute())
    SERVER = Path(OPTIONS.package_dir).resolve() / "server/server.py"
    if not SERVER.is_file():
        parser.error(f"Missing {SERVER}")
    unittest.main(argv=[sys.argv[0]], verbosity=2)
