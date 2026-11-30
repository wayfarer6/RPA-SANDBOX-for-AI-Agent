"""Run isolated and legacy MCP over real packaged STDIO (no container daemon needed)."""
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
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

    def test_explicit_personal_workspace_has_no_unauthenticated_lifecycle(self):
        workspace = Path(self.tmp.name).resolve() / "personal"
        workspace.mkdir()
        from unittest.mock import patch
        with patch.dict(os.environ, {"RPA_ISOLATED_ROOT": ""}):
            client = Client(sys.executable, self.entrypoint, [{"path": str(workspace)}], workspace)
        self.addCleanup(client.close)
        tools = {tool["name"] for tool in client.request("tools/list", {})["result"]["tools"]}
        self.assertIn("rpa_list_workflows", tools)
        self.assertFalse(any(name.startswith("rpa_sandbox_") for name in tools))
        self.assertTrue(client.tool("rpa_sandbox_start")["result"]["isError"])
        self.assertFalse((workspace / "sandbox").exists())

    def test_reconnect_isolation_and_revocation(self):
        root = Path(self.tmp.name).resolve() / "state"
        a, b = self.run_client(root), self.run_client(root)
        for client in (a, b):
            self.assertEqual(client.request("initialize", {})["result"]["serverInfo"]["name"], "rpa-sandbox-isolated")
        tools = {tool["name"]: tool for tool in a.request("tools/list", {})["result"]["tools"]}
        self.assertIn("rpa_sandbox_create", tools)
        self.assertNotIn("rpa_workspace_list", tools)
        self.assertNotIn("rpa_record_credential", tools)
        for name in tools.keys() - {"rpa_workflow_guide", "rpa_sandbox_create"}:
            self.assertTrue({"sandbox_id", "sandbox_token"}.issubset(tools[name]["inputSchema"]["required"]))

        grants = []
        # Race two separate MCP processes on the same persistent allocation directory.
        for invalid in ({}, {"agent_name": ""}, {"agent_name": " \u202e"}, {"agent_name": "x" * 81}):
            self.assertTrue(a.tool("rpa_sandbox_create", invalid)["result"]["isError"])
        labels = ("세이지", "Atlas")
        ids = [client.send("tools/call", {"name": "rpa_sandbox_create", "arguments": {"agent_name": label}})
               for client, label in zip((a, b), labels)]
        for client, sequence, label in zip((a, b), ids, labels):
            result = tool_data(client.receive(sequence))
            cid = result["sandbox_id"]
            self.assertEqual(UUID(cid).version, 4)
            self.assertEqual(result["agent_name"], label)
            identity = root / "sandboxes" / cid / "identity.json"
            self.assertEqual(json.loads(identity.read_text()), {"sandbox_id": cid, "agent_name": label})
            self.assertEqual(identity.stat().st_mode & 0o777, 0o600)
            grant = {key: result[key] for key in ("sandbox_id", "sandbox_token")}
            grants.append(grant)
            persisted = root / "sandboxes" / cid / "capability.json"
            self.assertNotIn(grant["sandbox_token"], persisted.read_text())
            self.assertEqual(persisted.stat().st_mode & 0o777, 0o600)
        one, two = grants
        self.assertNotEqual(one, two)
        self.assertTrue(a.tool("rpa_sandbox_create", {"agent_name": "extra"})["result"]["isError"])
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
        self.assertTrue(a.tool("rpa_sandbox_dispose", {**one, "confirm": 1})["result"]["isError"])
        tool_data(a.tool("rpa_create_collection", {**one, "title": "sandbox A"}))
        self.assertEqual(tool_data(b.tool("rpa_list_collections", two))["collections"], [])

        reopened = self.run_client(root)
        self.assertEqual(tool_data(reopened.tool("rpa_list_collections", one))["collections"][0]["title"], "sandbox A")
        self.assertEqual(tool_data(reopened.tool("rpa_sandbox_dispose", {**one, "confirm": True}))["status"], "disposed")
        self.assertTrue(a.tool("rpa_sandbox_status", one)["result"]["isError"])
        self.assertFalse((root / "sandboxes" / one["sandbox_id"]).exists())
        self.assertEqual(tool_data(b.tool("rpa_sandbox_status", two))["status"], "not_created")
        new = tool_data(a.tool("rpa_sandbox_create", {"agent_name": labels[0]}))
        self.assertNotEqual(new["sandbox_id"], one["sandbox_id"])


if __name__ == "__main__":
    unittest.main()
