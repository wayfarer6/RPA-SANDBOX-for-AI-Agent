"""Run isolated and legacy MCP over real packaged STDIO (no container daemon needed)."""
import json
import os
from pathlib import Path
import shutil
from socketserver import BaseRequestHandler, TCPServer
import subprocess
import sys
import tempfile
from threading import Thread
import unittest
from uuid import UUID

from test_multiworkspace_broker import Client, tool_data

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "integrations/rpa-mcp"


class IsolatedIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        bundle = Path(cls.tmp.name).resolve() / "bundle"
        server = bundle / "server"
        server.mkdir(parents=True)
        for script in CORE.glob("*.py"):
            shutil.copy2(script, server)
        for name in ("gui_recorder-v7.py", "apple_vision.py", "apple_vision.swift"):
            shutil.copy2(ROOT / "sample-rpa" / name, server)
        shutil.copytree(ROOT / "test_environment/Container/ubuntu", server / "sandbox")
        shutil.copytree(CORE / "skills", bundle / "skills")
        cls.entrypoint = server / "server.py"

    def run_client(self, directory, *, limit=2):
        from unittest.mock import patch
        with patch.dict(os.environ, {"RPA_ISOLATED_ROOT": str(directory), "RPA_ISOLATED_LIMIT": str(limit),
                                     "RPA_VNC_HOST": "unused.invalid", "VNC_PASSWORD": "host-secret"}):
            client = Client(sys.executable, self.entrypoint, [], directory)
        self.addCleanup(client.close)
        return client

    def test_operator_start_uses_authenticated_dispatch_without_returning_token(self):
        from unittest.mock import Mock, patch
        with patch.object(sys, "path", [str(self.entrypoint.parent), *sys.path]):
            from isolated import Isolated, START, tool_result
        service = object.__new__(Isolated)
        token = "S" * 43
        identifier = "40000000-4000-4000-8000-000000000001"
        service.operator_show = Mock(return_value={"sandbox_token": token})
        service.dispatch = Mock(return_value=tool_result({"status": "running", "extra": token}))
        self.assertEqual(service.operator_start(identifier), {"sandbox_id": identifier, "status": "running"})
        service.operator_show.assert_called_once_with(identifier, include_token=True)
        params = service.dispatch.call_args.args[0]["params"]
        self.assertEqual(params, {"name": START, "arguments": {
            "sandbox_id": identifier, "sandbox_token": token, "action": "start",
        }})
        service.dispatch.return_value = tool_result({"error": "USER_TAKEOVER_ACTIVE"}, failed=True)
        with self.assertRaisesRegex(ValueError, "Could not start"):
            service.operator_start(identifier)

    def test_worker_failure_does_not_replay_and_next_request_recovers(self):
        from unittest.mock import Mock, patch
        root = Path(self.tmp.name).resolve() / "worker-recovery"
        with patch.object(sys, "path", [str(self.entrypoint.parent), *sys.path]):
            import isolated

        service = isolated.Isolated({"RPA_ISOLATED_ROOT": str(root)}, "test")
        self.addCleanup(service.close)
        issued = service.create("worker test")["result"]["content"][0]["text"]
        saved = json.loads(issued)
        arguments = {name: saved[name] for name in ("sandbox_id", "sandbox_token")}
        bad = Mock()
        bad.call.side_effect = isolated.WorkspaceTransportError("simulated EOF")
        good = Mock()
        good.call.return_value = isolated.tool_result({"status": "running"})

        def request(number, name):
            return {"jsonrpc": "2.0", "id": number, "method": "tools/call",
                    "params": {"name": name, "arguments": arguments}}

        with patch.object(isolated, "WorkspaceConnection", side_effect=[bad, good]) as factory:
            failed = service.dispatch(request(1, "rpa_sandbox_stop"))["result"]
            self.assertTrue(failed["isError"])
            self.assertIn("was not retried", failed["content"][0]["text"])
            self.assertEqual(factory.call_count, 1)
            self.assertEqual(bad.call.call_count, 1)
            bad.close.assert_called_once()
            good.call.assert_not_called()

            recovered = service.dispatch(request(2, "rpa_sandbox_status"))
            self.assertEqual(tool_data(recovered)["status"], "running")
            self.assertEqual(factory.call_count, 2)
            self.assertEqual(good.call.call_args.args[0]["params"]["arguments"], {})

    def test_explicit_personal_workspace_has_no_unauthenticated_lifecycle(self):
        workspace = Path(self.tmp.name).resolve() / "personal"
        workspace.mkdir()
        from unittest.mock import patch
        with patch.dict(os.environ, {"RPA_ISOLATED_ROOT": ""}):
            client = Client(sys.executable, self.entrypoint, [{"path": str(workspace)}], workspace)
        self.addCleanup(client.close)
        tools = {tool["name"] for tool in client.request("tools/list", {})["result"]["tools"]}
        self.assertIn("rpa_list_workflows", tools)
        if os.name == "posix":
            self.assertIn("rpa_sandbox_files", tools)
        else:
            self.assertNotIn("rpa_sandbox_files", tools)
        forbidden = {
            "rpa_sandbox_status": {},
            "rpa_sandbox_start": {"action": "allocate", "agent_name": "unauthenticated"},
            "rpa_sandbox_stop": {},
            "rpa_sandbox_remove": {"confirm": True},
            "rpa_sandbox_create": {},
            "rpa_sandbox_dispose": {"confirm": True},
            "rpa_sandbox_remover": {"confirm": True},
            "rpa_sandbox_list": {},
            "rpa_sandbox_show": {"include_token": True},
            "rpa_sandbox_dev_run": {"command": "true"},
        }
        self.assertTrue(tools.isdisjoint(forbidden))
        for name, arguments in forbidden.items():
            with self.subTest(tool=name):
                self.assertTrue(client.tool(name, arguments)["result"]["isError"])
        self.assertFalse((workspace / "sandbox").exists())
        self.assertFalse((workspace / "sandboxes").exists())
        self.assertFalse((workspace / "operator-tokens").exists())

    def operator(self, root, *args, payload=None):
        command = [sys.executable, self.entrypoint.with_name("isolated.py"), "--root", str(root), *args]
        return subprocess.run(command, input=payload, capture_output=True, text=True, timeout=10)

    def test_external_vnc_only_grants_the_assigned_desktop(self):
        class Greeting(BaseRequestHandler):
            def handle(self):
                self.request.sendall(b"RFB 003.008\n")

        root = Path(self.tmp.name).resolve() / "external"
        with TCPServer(("127.0.0.1", 0), Greeting) as vnc:
            thread = Thread(target=vnc.serve_forever, daemon=True)
            thread.start()
            try:
                payload = json.dumps({"port": vnc.server_address[1], "password": "test-vnc-password"})
                cmd = ("create", "Qwen", "--sandbox-name", "Debian", "--vnc-stdin")
                created = self.operator(root, *cmd, payload=payload)
                self.assertEqual(created.returncode, 0, created.stderr)
                self.assertNotIn("password", created.stdout)
                key = json.loads(created.stdout)["sandbox_id"]
                duplicate = self.operator(root, *cmd, payload=payload)
                self.assertNotEqual(duplicate.returncode, 0)
                self.assertIn("already assigned", duplicate.stderr)
                with TCPServer(("127.0.0.1", 0), Greeting) as other:
                    listener = Thread(target=other.serve_forever, daemon=True)
                    listener.start()
                    other_port = other.server_address[1]
                    try:
                        edited = self.operator(root, "edit-vnc", key, str(other_port))
                        self.assertEqual(edited.returncode, 0, edited.stderr)
                        self.assertEqual(json.loads(edited.stdout), {"sandbox_id": key, "port": other_port})
                        saved = json.loads((root / "sandboxes" / key / "external-vnc.json").read_text())
                        self.assertEqual(saved, {"port": other_port, "password": "test-vnc-password", "enabled": True})
                        edited = self.operator(root, "edit-vnc", key, str(vnc.server_address[1]))
                        self.assertEqual(edited.returncode, 0, edited.stderr)
                    finally:
                        other.shutdown()
                        listener.join()
                pair = {"sandbox_id": key, "sandbox_token": json.loads(
                    self.operator(root, "show", key, "--include-token").stdout)["sandbox_token"]}
                client = self.run_client(root)
                status = tool_data(client.tool("rpa_sandbox_status", pair))
                self.assertEqual((status["status"], status["backend"]), ("running", "external_vnc"))
                self.assertNotIn("password", status)
                self.assertTrue(client.tool("rpa_sandbox_files", {**pair, "action": "list"})["result"]["isError"])
                self.assertEqual(tool_data(client.tool("rpa_sandbox_stop", pair))["status"], "stopped")
                self.assertEqual(tool_data(client.tool("rpa_sandbox_start", pair))["status"], "running")
                self.assertEqual(tool_data(client.tool("rpa_sandbox_remove", {**pair, "confirm": True}))["status"], "disposed")
                self.assertTrue(client.tool("rpa_sandbox_status", pair)["result"]["isError"])
            finally:
                vnc.shutdown()
                thread.join()

    def test_owner_admin_is_not_an_mcp_tool(self):
        root = Path(self.tmp.name).resolve() / "operator"
        create = self.operator(root, "create", "--", "-세이지")
        self.assertEqual(create.returncode, 0)
        metadata = json.loads(create.stdout)
        self.assertEqual(metadata["agent_name"], "-세이지")
        self.assertNotIn("sandbox_token", metadata)
        identifier = metadata["sandbox_id"]
        listed = json.loads(self.operator(root, "list").stdout)["sandboxes"]
        self.assertEqual(len(listed), 1)
        self.assertEqual(listed[0]["sandbox_id"], identifier)
        self.assertEqual(listed[0]["agent_name"], "-세이지")
        self.assertEqual(listed[0]["sandbox_name"], "-세이지 Sandbox")
        self.assertTrue(listed[0]["created_at"].endswith("Z"))
        self.assertIsNone(listed[0]["last_used_at"])
        self.assertNotIn("sandbox_token", json.loads(self.operator(root, "show", identifier).stdout))
        revealed = self.operator(root, "show", identifier, "--include-token")
        self.assertEqual(revealed.returncode, 0)
        token = json.loads(revealed.stdout)["sandbox_token"]
        escrow = root / "operator-tokens" / (identifier + ".json")
        self.assertTrue(escrow.is_file())
        self.assertEqual(escrow.stat().st_mode & 0o777, 0o600)
        self.assertEqual(escrow.parent.stat().st_mode & 0o777, 0o700)
        client = self.run_client(root)
        pair = {"sandbox_id": identifier, "sandbox_token": token}
        self.assertEqual(tool_data(client.tool("rpa_sandbox_status", pair))["status"], "not_created")
        stopped = self.operator(root, "stop", identifier)
        self.assertEqual(stopped.returncode, 0, stopped.stderr)
        self.assertEqual(json.loads(stopped.stdout)["status"], "not_created")
        self.assertTrue((root / "sandboxes" / identifier / "recordings").is_dir())
        self.assertTrue(escrow.is_file())
        self.assertTrue(client.tool("rpa_sandbox_show", {**pair, "include_token": True})["result"]["isError"])
        remote = tool_data(client.tool("rpa_sandbox_start", {"action": "allocate", "agent_name": "자동화", "sandbox_name": "정산"}))
        restored = json.loads(self.operator(root, "show", remote["sandbox_id"], "--include-token").stdout)
        self.assertTrue(restored["sandbox_token"] == remote["sandbox_token"])
        self.assertNotEqual(self.operator(root, "dispose", identifier).returncode, 0)
        self.assertEqual(json.loads(self.operator(root, "dispose", identifier, "--confirm").stdout)["status"], "disposed")
        self.assertFalse(escrow.exists())
        self.assertNotEqual(self.operator(root, "show", identifier, "--include-token").returncode, 0)

    def test_reconnect_isolation_and_revocation(self):
        root = Path(self.tmp.name).resolve() / "state"
        a, b = self.run_client(root), self.run_client(root)
        for client in (a, b):
            initialized = client.request("initialize", {})["result"]
            self.assertEqual(initialized["serverInfo"]["name"], "rpa-sandbox-isolated")
            for key in ("RPA_SANDBOX_TOKEN_<AGENT_KEY>", "RPA_SANDBOX_ID_<AGENT_KEY>"):
                self.assertIn(key, initialized["instructions"])
                guide = json.dumps(client.tool("rpa_workflow_guide"))
                self.assertIn(key, guide)
            self.assertIn("never overwrite", initialized["instructions"])
        tools = {tool["name"]: tool for tool in a.request("tools/list", {})["result"]["tools"]}
        self.assertIn("rpa_sandbox_remove", tools)
        self.assertNotIn("rpa_sandbox_create", tools)
        self.assertNotIn("rpa_sandbox_dispose", tools)
        self.assertNotIn("rpa_sandbox_remover", tools)
        self.assertNotIn("action", tools["rpa_sandbox_stop"]["inputSchema"]["properties"])
        self.assertIn("oneOf", tools["rpa_sandbox_start"]["inputSchema"])
        self.assertNotIn("rpa_workspace_list", tools)
        self.assertNotIn("rpa_record_credential", tools)
        for name in tools.keys() - {"rpa_workflow_guide", "rpa_sandbox_start"}:
            self.assertTrue({"sandbox_id", "sandbox_token"}.issubset(tools[name]["inputSchema"]["required"]))

        grants = []
        # Race two separate MCP processes on the same persistent allocation directory.
        for invalid in ({}, {"agent_name": ""}, {"agent_name": " \u202e"}, {"agent_name": "x" * 81}):
            self.assertTrue(a.tool("rpa_sandbox_start", {"action": "allocate", **invalid})["result"]["isError"])
        labels = ("세이지", "Atlas")
        ids = [client.send("tools/call", {"name": "rpa_sandbox_start", "arguments": {"action": "allocate", "agent_name": label, "sandbox_name": label + " 작업실"}})
               for client, label in zip((a, b), labels)]
        for client, sequence, label in zip((a, b), ids, labels):
            result = tool_data(client.receive(sequence))
            cid = result["sandbox_id"]
            self.assertEqual(UUID(cid).version, 4)
            self.assertEqual(result["agent_name"], label)
            identity = root / "sandboxes" / cid / "identity.json"
            metadata = json.loads(identity.read_text())
            self.assertEqual(metadata["sandbox_id"], cid)
            self.assertEqual(metadata["agent_name"], label)
            self.assertEqual(metadata["sandbox_name"], label + " 작업실")
            self.assertEqual(metadata["created_at"], result["created_at"])
            self.assertIsNone(metadata["last_used_at"])
            self.assertEqual(identity.stat().st_mode & 0o777, 0o600)
            grant = {key: result[key] for key in ("sandbox_id", "sandbox_token")}
            grants.append(grant)
            persisted = root / "sandboxes" / cid / "capability.json"
            self.assertNotIn(grant["sandbox_token"], persisted.read_text())
            self.assertEqual(persisted.stat().st_mode & 0o777, 0o600)
        one, two = grants
        self.assertNotEqual(one, two)
        self.assertTrue(a.tool("rpa_sandbox_start", {"action": "allocate", "agent_name": "extra"})["result"]["isError"])
        for option in ({}, {"sandbox_id": one["sandbox_id"]},
                       {**one, "sandbox_token": two["sandbox_token"]},
                       {**one, "sandbox_id": "../../default"}):
            reply = a.tool("rpa_list_workflows", option)
            self.assertTrue(reply["result"]["isError"])
            self.assertEqual(json.loads(reply["result"]["content"][0]["text"])["error"], "Invalid or expired sandbox credentials.")
        self.assertEqual(tool_data(a.tool("rpa_sandbox_status", one))["status"], "not_created")
        gate = a.tool("rpa_read_screen", {**one, "ocr": False})["result"]
        self.assertTrue(gate["isError"])
        self.assertIn("Start this sandbox", gate["content"][0]["text"])
        self.assertTrue(a.tool("rpa_sandbox_remove", {**one, "confirm": 1})["result"]["isError"])
        self.assertTrue(a.tool("rpa_sandbox_remove", {**one, "sandbox_token": two["sandbox_token"], "confirm": True})["result"]["isError"])
        self.assertTrue(a.tool("rpa_sandbox_stop", {**one, "action": "dispose", "confirm": True})["result"]["isError"])
        tool_data(a.tool("rpa_sandbox_stop", one))
        tool_data(a.tool("rpa_create_collection", {**one, "title": "sandbox A"}))
        dates = json.loads(self.operator(root, "show", one["sandbox_id"]).stdout)
        self.assertEqual(dates["sandbox_name"], "세이지 작업실")
        self.assertTrue(dates["last_used_at"].endswith("Z"))
        self.assertEqual(tool_data(b.tool("rpa_list_collections", two))["collections"], [])

        reopened = self.run_client(root)
        self.assertEqual(tool_data(reopened.tool("rpa_list_collections", one))["collections"][0]["title"], "sandbox A")
        self.assertEqual(tool_data(reopened.tool("rpa_sandbox_remove", {**one, "confirm": True}))["status"], "disposed")
        self.assertTrue(a.tool("rpa_sandbox_status", one)["result"]["isError"])
        self.assertFalse((root / "sandboxes" / one["sandbox_id"]).exists())
        self.assertEqual(tool_data(b.tool("rpa_sandbox_status", two))["status"], "not_created")
        new = tool_data(a.tool("rpa_sandbox_start", {"action": "allocate", "agent_name": labels[0]}))
        self.assertNotEqual(new["sandbox_id"], one["sandbox_id"])


if __name__ == "__main__":
    unittest.main()
