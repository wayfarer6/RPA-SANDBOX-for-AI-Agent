"""Integration tests with a disposable, benign line-oriented MCP child."""

import hashlib
import http.client
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import subprocess
import time
import unittest
from unittest.mock import patch

from gateway import Gateway, load_config

VERSION = "2025-11-25"
ORIGIN = "https://mcp.example.test"
ALPHA = "a" * 43
BRAVO = "b" * 43
CHARLIE = "c" * 43
FAKE_CHILD = '''
import hashlib, json, os, secrets, sys, time, uuid
from pathlib import Path
count = 0
names = ("rpa_list_workflows", "rpa_read_screen", "rpa_replay_workflow", "rpa_workspace_create",
         "rpa_sandbox_start", "rpa_sandbox_stop", "rpa_sandbox_remove", "rpa_sandbox_create",
         "rpa_sandbox_dispose", "rpa_sandbox_status")
isolated = os.environ.get("RPA_ISOLATED_ROOT")
if isolated:
    assert not any(name in os.environ for name in ("RPA_WORKSPACE", "RPA_RECORDINGS_DIR", "RPA_VNC_HOST", "VNC_PASSWORD"))
    root = Path(isolated)
for line in sys.stdin:
    msg = json.loads(line)
    if "id" not in msg:
        continue
    method = msg["method"]
    if method == "initialize":
        name = "rpa-sandbox-isolated" if isolated and not (root / "old-bundle").exists() else "mock"
        data = {"protocolVersion": "2025-11-25", "serverInfo": {"name": name, "version": "1"}, "capabilities": {"tools": {}}}
    elif method == "tools/list":
        fields = {"workspace_id": {}}
        required = []
        if isolated:
            fields.update(sandbox_id={}, sandbox_token={})
            required = ["sandbox_id", "sandbox_token"]
        data = {"tools": [{"name": n, "inputSchema": {"properties": fields,
                           "required": required + (["confirm"] if n == "rpa_sandbox_remove" else [])}} for n in names]}
    elif isolated:
        params = msg.get("params", {})
        name, args = params.get("name"), params.get("arguments", {})
        if name == "rpa_sandbox_start" and args.get("action") == "allocate":
            key, secret = str(uuid.uuid4()), secrets.token_urlsafe(32)
            (root / key).write_text(hashlib.sha256(secret.encode()).hexdigest())
            data = {"isError": False, "content": [{"type": "text", "text": json.dumps({
                "sandbox_id": key, "sandbox_token": secret, "agent_name": args["agent_name"],
                "sandbox_name": args.get("sandbox_name")})}]}
        else:
            item = root / args["sandbox_id"]
            if not item.exists() or hashlib.sha256(args["sandbox_token"].encode()).hexdigest() != item.read_text():
                data = {"isError": True, "content": []}
            elif name == "rpa_sandbox_remove":
                if args.get("confirm") is not True:
                    data = {"isError": True, "content": []}
                else:
                    item.unlink()
                    data = {"isError": False, "content": [{"type": "text", "text": "disposed"}]}
            else:
                data = {"isError": False, "content": [{"type": "text", "text": json.dumps({"sandbox_id": item.name})}]}
    else:
        count += 1
        if msg.get("params", {}).get("name") == "rpa_replay_workflow":
            open(os.path.join(os.environ["RPA_WORKSPACE"], "active"), "w").close()
            time.sleep(0.35)
        data = {"pid": os.getpid(), "count": count, "workspace": os.environ["RPA_WORKSPACE"], "recordings": os.environ["RPA_RECORDINGS_DIR"]}
    print(json.dumps({"jsonrpc": "2.0", "id": msg["id"], "result": data}), flush=True)
'''


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def rpc(method, identifier=1, params=None):
    value = {"jsonrpc": "2.0", "method": method}
    if identifier is not None:
        value["id"] = identifier
    if params is not None:
        value["params"] = params
    return value


class GatewayIntegration(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        folder = self.root / "bundle/server"
        folder.mkdir(parents=True)
        source = os.environ.get("RPA_TEST_ISOLATED_BUNDLE")
        if source and self._testMethodName == "test_isolated_profile_reconnect_and_cross_access":
            self.bundle = Path(source).resolve()
        else:
            (folder / "server.py").write_text(FAKE_CHILD)
            self.bundle = self.root / "bundle"
        self.environments = {}
        for name in ("alpha", "bravo"):
            workspace = self.root / name / "workspace"
            recordings = self.root / name / "recordings"
            workspace.mkdir(parents=True)
            recordings.mkdir(parents=True)
            self.environments[name] = {
                "workspace": str(workspace), "recordings": str(recordings),
                "allow_replay": name == "bravo",
            }
        vnc = self.root / "bravo/vnc.json"
        vnc.write_text(json.dumps({"RPA_VNC_HOST": "127.0.0.1", "RPA_VNC_PORT": "5900"}))
        vnc.chmod(0o600)
        self.environments["bravo"]["env_file"] = str(vnc)
        self.isolated_root = self.root / "isolated-fixture"
        self.isolated_root.mkdir(mode=0o700)
        self.environments["isolated"] = {"isolated_root": str(self.isolated_root), "isolated_limit": 4}
        self.config = self.root / "config/gateway.json"
        self.config.parent.mkdir()
        self.raw_config = {
            "port": 8787, "allowed_origins": [ORIGIN], "python": sys.executable,
            "bundle": str(self.bundle),
            "tokens": {
                "team-a": {"sha256": digest(ALPHA), "environments": ["alpha", "bravo", "isolated"]},
                "team-b": {"sha256": digest(BRAVO), "environments": ["alpha"]},
                "team-c": {"sha256": digest(CHARLIE), "environments": ["bravo", "isolated"]},
            },
            "environments": self.environments,
        }
        self.config.write_text(json.dumps(self.raw_config))
        self.config.chmod(0o600)
        _, origins, environments, grants = load_config(self.config)
        self.server = Gateway(0, origins, environments, grants)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.clean_http)

    def clean_http(self):
        self.server.shutdown()
        self.thread.join(timeout=2)
        self.server.server_close()

    def request(self, method="POST", token=ALPHA, environment="alpha", payload=None, session=None, **headers):
        con = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=4)
        try:
            body = None if payload is None else json.dumps(payload)
            if body is not None:
                headers.setdefault("Content-Type", "application/json")
                headers.setdefault("Accept", "application/json, text/event-stream")
            if token:
                headers["Authorization"] = "Bearer " + token
            if session:
                headers["MCP-Session-Id"] = session
                headers.setdefault("MCP-Protocol-Version", VERSION)
            con.request(method, f"/mcp/{environment}", body, headers)
            result = con.getresponse()
            raw = result.read()
            return result.status, result.headers, json.loads(raw) if raw else None
        finally:
            con.close()

    def initialize(self, token=ALPHA, environment="alpha", **headers):
        return self.request(token=token, environment=environment, payload=rpc("initialize", params={
            "protocolVersion": VERSION, "capabilities": {}, "clientInfo": {"name": "test", "version": "1"},
        }), **headers)

    def test_discovery_lifecycle_content_types(self):
        status, headers, data = self.initialize(Origin=ORIGIN)
        self.assertEqual(status, 200)
        self.assertEqual(headers["MCP-Protocol-Version"], VERSION)
        self.assertEqual(data["result"]["serverInfo"]["name"], "mock")
        session = headers["MCP-Session-Id"]
        self.assertEqual(self.request(payload=rpc("notifications/initialized", None), session=session)[0], 202)
        status, _, response = self.request(payload=rpc("tools/list"), session=session)
        self.assertEqual(status, 200)
        self.assertEqual([x["name"] for x in response["result"]["tools"]], ["rpa_list_workflows"])
        self.assertNotIn("workspace_id", response["result"]["tools"][0]["inputSchema"]["properties"])
        self.assertEqual(self.request("GET", session=session)[0], 405)
        self.assertEqual(self.request("DELETE", session=session)[0], 204)
        self.assertEqual(self.request(payload=rpc("tools/list"), session=session)[0], 404)

    def test_missing_invalid_and_cross_environment_auth(self):
        for credential in (None, "x" * 43, "short"):
            self.assertEqual(self.initialize(credential)[0], 401)
        self.assertEqual(self.initialize(BRAVO, "bravo")[0], 401)
        self.assertEqual(self.initialize(ALPHA, "not-configured")[0], 401)
        self.assertFalse(self.server.sessions)

    def test_origin_and_host_rejection_before_spawning(self):
        for untrusted in ("null", "http://mcp.example.test", ORIGIN + "/", "https://bad.example.test"):
            with self.subTest(untrusted=untrusted):
                self.assertEqual(self.initialize(Origin=untrusted)[0], 403)
        self.assertEqual(self.initialize(Host="evil.example.test")[0], 403)
        self.assertFalse(self.server.sessions)

    def test_tokens_cannot_share_sessions_even_in_shared_environment(self):
        session = self.initialize(ALPHA)[1]["MCP-Session-Id"]
        self.assertEqual(self.request(token=BRAVO, session=session, payload=rpc("ping"))[0], 404)
        self.assertEqual(self.request(token=ALPHA, environment="bravo", session=session, payload=rpc("ping"))[0], 404)
        self.assertEqual(self.request("DELETE", token=BRAVO, session=session)[0], 404)
        self.assertEqual(self.request(token=ALPHA, session=session, payload=rpc("ping"))[0], 200)

    def test_independent_sessions_and_profile_roots(self):
        one = self.initialize()[1]["MCP-Session-Id"]
        two = self.initialize()[1]["MCP-Session-Id"]
        bravo = self.initialize(environment="bravo")[1]["MCP-Session-Id"]
        pids = set()
        for session, env in ((one, "alpha"), (two, "alpha"), (bravo, "bravo")):
            status, _, body = self.request(environment=env, session=session, payload=rpc("tools/call", params={
                "name": "rpa_list_workflows",
            }))
            self.assertEqual(status, 200)
            result = body["result"]
            self.assertEqual(result["count"], 1)
            self.assertEqual(result["workspace"], self.environments[env]["workspace"])
            self.assertEqual(result["recordings"], self.environments[env]["recordings"])
            pids.add(result["pid"])
        self.assertEqual(len(pids), 3)

    def test_default_refuses_capture_replay_workspace_and_lifecycle_tools(self):
        session = self.initialize()[1]["MCP-Session-Id"]
        for name, arguments in (
            ("rpa_read_screen", {}), ("rpa_replay_workflow", {}), ("rpa_sandbox_start", {}),
            ("rpa_workspace_create", {}), ("rpa_list_workflows", {"workspace_id": "foreign"}),
        ):
            result = self.request(session=session, payload=rpc("tools/call", params={"name": name, "arguments": arguments}))[2]
            self.assertTrue(result["result"]["isError"])

    def test_bad_protocol_and_session_limits(self):
        session = self.initialize()[1]["MCP-Session-Id"]
        self.assertEqual(self.request(session=session, payload=rpc("ping"), **{"MCP-Protocol-Version": "2025-03-26"})[0], 400)
        with patch("gateway.MAX_PER_PROFILE", 1):
            self.assertEqual(self.initialize()[0], 429)
        with patch("gateway.MAX_CALLS_PER_SESSION", 1):
            self.assertEqual(self.request(session=session, payload=rpc("ping"))[0], 200)
            self.assertEqual(self.request(session=session, payload=rpc("ping"))[0], 404)

    def test_replay_opt_in_and_mutual_exclusion(self):
        a = self.initialize(environment="bravo")[1]["MCP-Session-Id"]
        b = self.initialize(CHARLIE, "bravo")[1]["MCP-Session-Id"]
        discovered = self.request(environment="bravo", session=a, payload=rpc("tools/list"))[2]
        self.assertIn("rpa_replay_workflow", {entry["name"] for entry in discovered["result"]["tools"]})
        request = rpc("tools/call", params={"name": "rpa_replay_workflow", "arguments": {"workflow": "example"}})
        result = []
        first = threading.Thread(target=lambda: result.append(self.request(environment="bravo", session=a, payload=request)[0]))
        first.start()
        deadline = time.monotonic() + 2
        marker = Path(self.environments["bravo"]["workspace"], "active")
        while not marker.exists() and time.monotonic() < deadline:
            time.sleep(0.01)
        self.assertTrue(marker.exists())
        self.assertEqual(self.request(token=CHARLIE, environment="bravo", session=b, payload=request)[0], 409)
        first.join(timeout=3)
        self.assertEqual(result, [200])

    def isolated_call(self, session, tool, args=None, *, token=ALPHA):
        status, headers, body = self.request(token=token, environment="isolated", session=session,
                                            payload=rpc("tools/call", params={"name": tool, "arguments": args or {}}))
        self.assertEqual(status, 200)
        self.assertEqual(headers["Cache-Control"], "no-store")
        return body["result"]

    def test_isolated_profile_reconnect_and_cross_access(self):
        self.assertEqual(self.initialize(BRAVO, "isolated")[0], 401)
        self.assertEqual(self.initialize(ALPHA, "isolated", Origin="https://untrusted.test")[0], 403)
        status, headers, _ = self.initialize(ALPHA, "isolated")
        self.assertEqual(status, 200)
        a = headers["MCP-Session-Id"]
        b = self.initialize(CHARLIE, "isolated")[1]["MCP-Session-Id"]
        listing = self.request(environment="isolated", session=a, payload=rpc("tools/list"))[2]
        tools = {row["name"]: row["inputSchema"]["properties"] for row in listing["result"]["tools"]}
        self.assertNotIn("rpa_sandbox_create", tools)
        self.assertNotIn("rpa_sandbox_dispose", tools)
        self.assertIn("rpa_sandbox_remove", tools)
        self.assertIn("sandbox_token", tools["rpa_sandbox_status"])
        self.assertNotIn("workspace_id", tools["rpa_sandbox_status"])
        self.assertNotIn("rpa_workspace_create", tools)
        self.assertNotIn("rpa_replay_workflow", tools)
        self.assertTrue(self.isolated_call(a, "rpa_sandbox_status")["isError"])
        self.assertTrue(self.isolated_call(a, "rpa_workspace_create")["isError"])
        self.assertTrue(self.isolated_call(a, "rpa_sandbox_create", {"agent_name": "Sage"})["isError"])

        self.assertTrue(self.isolated_call(a, "rpa_sandbox_start", {"action": "allocate"})["isError"])
        self.assertTrue(self.isolated_call(a, "rpa_sandbox_start", {"action": "allocate", "agent_name": "Sage",
                                                                   "sandbox_token": "x" * 43})["isError"])
        self.assertTrue(self.isolated_call(a, "rpa_sandbox_stop", {"action": "dispose", "confirm": True})["isError"])

        def provision(name, session, bearer):
            sandbox_name = "Room for " + name
            response = self.isolated_call(session, "rpa_sandbox_start",
                                          {"action": "allocate", "agent_name": name, "sandbox_name": sandbox_name}, token=bearer)
            self.assertFalse(response["isError"], response)
            info = json.loads(response["content"][0]["text"])
            self.assertEqual(info["agent_name"], name)
            self.assertEqual(info["sandbox_name"], sandbox_name)
            return {key: info[key] for key in ("sandbox_id", "sandbox_token")}

        a_key, b_key = provision("Sage", a, ALPHA), provision("Atlas", b, CHARLIE)
        self.assertNotEqual(a_key["sandbox_id"], b_key["sandbox_id"])
        spoofed = dict(a_key, sandbox_token=b_key["sandbox_token"])
        self.assertTrue(self.isolated_call(b, "rpa_sandbox_status", spoofed, token=CHARLIE)["isError"])
        self.assertTrue(self.isolated_call(b, "rpa_sandbox_remove", dict(spoofed, confirm=True), token=CHARLIE)["isError"])
        self.assertTrue(self.isolated_call(a, "rpa_sandbox_dispose", dict(a_key, confirm=True))["isError"])
        self.assertEqual(self.request("DELETE", environment="isolated", session=a)[0], 204)
        a = self.initialize(ALPHA, "isolated")[1]["MCP-Session-Id"]
        status = self.isolated_call(a, "rpa_sandbox_status", a_key)
        self.assertFalse(status["isError"], status)
        self.assertNotIn(a_key["sandbox_token"], json.dumps(status))
        self.assertTrue(self.isolated_call(a, "rpa_sandbox_stop", dict(a_key, action="dispose", confirm=True))["isError"])
        self.assertTrue(self.isolated_call(a, "rpa_sandbox_remove", a_key)["isError"])
        self.assertFalse(self.isolated_call(a, "rpa_sandbox_remove", dict(a_key, confirm=True))["isError"])
        self.assertTrue(self.isolated_call(a, "rpa_sandbox_status", a_key)["isError"])
        self.assertFalse(self.isolated_call(b, "rpa_sandbox_status", b_key, token=CHARLIE)["isError"])

    def test_isolated_profile_fails_closed_with_old_mcpb(self):
        (self.isolated_root / "old-bundle").touch()
        self.assertEqual(self.initialize(ALPHA, "isolated")[0], 502)
        self.assertFalse(self.server.sessions)
        self.assertEqual(self.initialize(ALPHA, "alpha")[0], 200)

    def test_fixed_replay_requires_explicit_host_and_port(self):
        del self.environments["bravo"]["env_file"]
        self.config.write_text(json.dumps(self.raw_config))
        with self.assertRaisesRegex(ValueError, "explicit VNC host and port"):
            load_config(self.config)

    def test_installer_bootstrap_creates_no_default_or_sandbox_and_keeps_upgrade(self):
        installer = Path(__file__).with_name("install.sh").read_text()
        bootstrap = installer.split("import hashlib, json, os, pathlib, secrets, sys, tempfile\n", 1)[1].split("\nPY\n", 1)[0]
        bootstrap = "import hashlib, json, os, pathlib, secrets, sys, tempfile\nos.umask(0o077)\n" + bootstrap
        target = self.root / "installation"
        (target / "config").mkdir(parents=True)
        host_bundle = target / "releases/v1.2.3/server"
        host_bundle.mkdir(parents=True)
        (host_bundle / "server.py").write_text(FAKE_CHILD)
        command = [sys.executable, "-c", bootstrap, str(target), sys.executable, "v1.2.3", "8877", "0", "podman"]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("isolated-mode-capable MCPB", result.stderr)
        (host_bundle / "isolated.py").touch()
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        config = target / "config/gateway.json"
        installed = json.loads(config.read_text())
        self.assertEqual(set(installed["environments"]), {"agent-sandboxes"})
        self.assertEqual(set(installed["tokens"]), {"first-agent"})
        profile = load_config(config)[2]["agent-sandboxes"]
        self.assertEqual(profile.env["RPA_ISOLATED_ENGINE"], "podman")
        self.assertEqual(list(Path(profile.isolated_root).iterdir()), [])
        self.assertFalse((target / "workspaces").exists())
        self.assertFalse((target / "recordings").exists())
        self.assertNotIn((target / "config/first-agent.token").read_text().strip(), result.stdout)
        # A gateway upgrade must leave pre-existing profiles alone.
        legacy = self.raw_config.copy()
        config.write_text(json.dumps(legacy))
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(config.read_text()), legacy)

    def test_isolated_profile_config_validates_paths_and_never_adds_fixed_settings(self):
        config = self.raw_config["environments"]["isolated"]
        config["workspace"] = self.environments["alpha"]["workspace"]
        self.config.write_text(json.dumps(self.raw_config))
        with self.assertRaisesRegex(ValueError, "must not include fixed"):
            load_config(self.config)
        del config["workspace"]
        self.isolated_root.chmod(0o755)
        self.config.write_text(json.dumps(self.raw_config))
        with self.assertRaisesRegex(ValueError, "owner-only"):
            load_config(self.config)
        self.isolated_root.chmod(0o700)
        config["isolated_root"] = self.environments["alpha"]["workspace"]
        Path(config["isolated_root"]).chmod(0o700)
        self.config.write_text(json.dumps(self.raw_config))
        with self.assertRaisesRegex(ValueError, "must not share"):
            load_config(self.config)

    def test_manage_add_isolated_validates_bundle_and_creates_private_root(self):
        manage = Path(__file__).with_name("manage.py")
        command = [sys.executable, str(manage), "--config", str(self.config),
                   "add-isolated-environment", "team", "--engine", "podman", "--limit", "3"]
        refused = subprocess.run(command, capture_output=True, text=True)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("isolated-mode-capable MCPB", refused.stderr)
        (self.bundle / "server" / "isolated.py").touch()
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        profile = load_config(self.config)[2]["team"]
        self.assertEqual(profile.env["RPA_ISOLATED_ENGINE"], "podman")
        self.assertEqual(profile.env["RPA_ISOLATED_LIMIT"], "3")
        self.assertEqual(Path(profile.isolated_root).stat().st_mode & 0o777, 0o700)

    def test_local_sandbox_admin_uses_trusted_profile_and_hides_tokens(self):
        source = os.environ.get("RPA_TEST_ISOLATED_BUNDLE")
        if source:
            self.raw_config["bundle"] = str(Path(source).resolve())
            self.config.write_text(json.dumps(self.raw_config))
        else:
            (self.bundle / "server" / "isolated.py").write_text("""
import json, sys
from pathlib import Path
assert sys.argv[1:7] == ["--root", sys.argv[2], "--engine", "docker", "--limit", "4"]
assert Path(sys.argv[2]).name == "isolated-fixture"
assert sys.argv[7] != "create" or sys.argv[8:] == ["--sandbox-name=Room", "--", "-Sage"]
item = {"sandbox_id": "274b8d33-57ef-4019-84e5-fd2f3d08b09f", "agent_name": "-Sage", "sandbox_token": "s" * 43,
        "sandbox_name": "Room", "created_at": "2026-11-30T00:00:00Z", "last_used_at": None}
if sys.argv[7] == "dispose":
    assert sys.argv[8:] == [item["sandbox_id"], "--confirm"]
    item = {"sandbox_id": item["sandbox_id"], "status": "disposed", "sandbox_token": "s" * 43}
print(json.dumps({"sandboxes": [item]} if sys.argv[7] == "list" else item))
""")
        command = [sys.executable, str(Path(__file__).with_name("cli.py")), "--root", str(self.root), "sandbox"]

        def admin(*args, success=True):
            result = subprocess.run([*command, *args], capture_output=True, text=True)
            if success:
                self.assertEqual(result.returncode, 0, result.stderr)
                return json.loads(result.stdout)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(result.stdout)
            return result.stderr

        self.assertIn("does not identify", admin("--profile", "alpha", "list", success=False))
        duplicate_root = subprocess.run([*command[:4], "--root", str(self.root / "other"), "sandbox", "list"],
                                        capture_output=True, text=True)
        self.assertNotEqual(duplicate_root.returncode, 0)
        self.assertNotIn("sandbox_id", duplicate_root.stdout)
        self.assertIn("sandbox UUID", admin("show", "../../secrets", success=False))
        created = admin("create", "--sandbox-name", "Room", "--", "-Sage")
        self.assertEqual(created["sandbox_name"], "Room")
        identifier = created["sandbox_id"]
        found = admin("list")["sandboxes"]
        self.assertTrue(any(row["sandbox_id"] == identifier and row["agent_name"] == "-Sage" for row in found))
        self.assertNotIn("sandbox_token", created)
        self.assertTrue({"sandbox_name", "created_at", "last_used_at"} <= admin("show", identifier).keys())
        self.assertTrue(all("sandbox_token" not in row for row in found))
        self.assertNotIn("sandbox_token", admin("show", identifier))
        self.assertEqual(len(admin("--profile", "isolated", "show", identifier, "--include-token")["sandbox_token"]), 43)
        self.assertIn("--confirm", admin("dispose", identifier, success=False))
        self.assertEqual(admin("dispose", identifier, "--confirm"), {"sandbox_id": identifier, "status": "disposed"})
        if source:
            self.assertFalse(any(row["sandbox_id"] == identifier for row in admin("list")["sandboxes"]))
            admin("show", identifier, "--include-token", success=False)

    def test_private_config_and_separate_directories(self):
        self.config.chmod(0o644)
        with self.assertRaisesRegex(ValueError, "owner-only"):
            load_config(self.config)
        self.config.chmod(0o600)
        self.raw_config["environments"]["bravo"]["recordings"] = self.environments["alpha"]["recordings"]
        self.config.write_text(json.dumps(self.raw_config))
        with self.assertRaisesRegex(ValueError, "must not share"):
            load_config(self.config)


if __name__ == "__main__":
    unittest.main()
