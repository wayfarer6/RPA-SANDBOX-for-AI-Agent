"""Test a staged desktop using the local launcher and private HTTP gateway (POSIX)."""
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
from uuid import UUID

resources = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(resources))
client = sys.argv[2:] or [sys.executable, str(resources / "welcome.py")]

with tempfile.TemporaryDirectory() as temp:
    workspace = Path(temp)
    os.environ["RPA_DESKTOP_PROFILE"] = str(workspace / "profile.json")
    from agent_sandboxes import operator
    from runtime import PROFILE, isolated_root, select, write
    from http_connection import DesktopHTTP
    env = dict(os.environ)
    env.pop("RPA_DESKTOP_MCP_MODE", None)
    profile = select(workspace)
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        profile["mcp_port"] = probe.getsockname()[1]
    # Do not provide mcp_mode; private is the default for fresh POSIX profiles.
    profile.update(mcp_isolated_token=secrets.token_hex(32))
    write(PROFILE, profile)
    private_env = dict(env, RPA_DESKTOP_MCP_MODE="isolated")
    root_dir = isolated_root()
    assert root_dir.stat().st_mode & 0o777 == 0o700

    def request(method, **params):
        return json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}) + "\n"

    def exchange_envelope(message, client_env=private_env):
        reply = subprocess.run([*client, "--mcp"], input=message, text=True,
                               capture_output=True, timeout=30, env=client_env, check=True)
        return json.loads(reply.stdout)

    def exchange(message):
        return exchange_envelope(message)["result"]

    def tool(name, **arguments):
        return exchange(request("tools/call", name=name, arguments=arguments))

    def data(result):
        assert not result.get("isError"), "MCP tool rejected the staging check"
        return result.get("structuredContent") or json.loads(result["content"][0]["text"])

    def owner(*args):
        return operator(sys.executable, resources / "server/isolated.py", root_dir, "docker", *args)

    agents = [owner("create", "--", name) for name in ("desktop-first", "desktop-second")]
    assert all("sandbox_token" not in item for item in agents)
    first, second = (
        {key: item[key] for key in ("sandbox_id", "sandbox_token")}
        for item in (owner("show", agent["sandbox_id"], "--include-token") for agent in agents)
    )

    proc = subprocess.Popen([sys.executable, resources / "gateway.py"], env=env,
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        assert proc.stdout.readline().strip() == b"READY"
        assert exchange(request("initialize", protocolVersion="2025-11-25"))["serverInfo"]["name"] == "rpa-sandbox-isolated"
        discovered = {result["name"] for result in exchange(request("tools/list"))["tools"]}
        assert {"rpa_sandbox_start", "rpa_sandbox_stop", "rpa_sandbox_status", "rpa_sandbox_remove"} <= discovered
        assert discovered.isdisjoint({"rpa_sandbox_create", "rpa_sandbox_dispose", "rpa_workspace_list"})
        for name, arguments in (("rpa_sandbox_create", {"agent_name": "remote-attempt"}),
                                ("rpa_sandbox_dispose", {**first, "confirm": True})):
            response = exchange_envelope(request("tools/call", name=name, arguments=arguments))
            assert "error" in response or response.get("result", {}).get("isError"), "MCP exposed an additional lifecycle tool name."
        legacy = subprocess.run([*client, "--mcp"], input=request("tools/list"), text=True,
                                capture_output=True, timeout=30, env=env)
        assert legacy.returncode != 0, "Legacy connector must not enter the private listener."
        assert len(owner("list")["sandboxes"]) == 2
        remote = data(tool("rpa_sandbox_start", action="allocate", agent_name="desktop-mcp", sandbox_name="Desktop Replay"))
        assert UUID(remote["sandbox_id"]).version == 4 and remote["status"] == "not_created"
        assert remote["sandbox_name"] == "Desktop Replay"
        assert len(owner("list")["sandboxes"]) == 3
        remote_credentials = {key: remote[key] for key in ("sandbox_id", "sandbox_token")}
        denied = {**remote_credentials, "sandbox_token": first["sandbox_token"]}
        assert tool("rpa_sandbox_remove", confirm=True, **denied)["isError"]
        assert tool("rpa_sandbox_stop", action="dispose", confirm=True, **remote_credentials)["isError"]
        assert tool("rpa_sandbox_remove", confirm=False, **remote_credentials)["isError"]
        assert data(tool("rpa_sandbox_remove", confirm=True, **remote_credentials))["status"] == "disposed"
        assert tool("rpa_sandbox_status", **remote_credentials)["isError"]
        assert UUID(first["sandbox_id"]).version == 4
        assert first["sandbox_id"] != second["sandbox_id"] and first["sandbox_token"] != second["sandbox_token"]
        # Every invocation above uses a fresh stdio process and relay session.
        data(tool("rpa_sandbox_status", **first))
        data(tool("rpa_sandbox_status", **second))
        assert tool("rpa_sandbox_status", sandbox_id=second["sandbox_id"],
                    sandbox_token=first["sandbox_token"])["isError"]
        info = owner("show", second["sandbox_id"])
        assert info["created_at"].endswith("Z") and info["last_used_at"] is None
        assert tool("rpa_list_workflows", sandbox_id=second["sandbox_id"],
                    sandbox_token=first["sandbox_token"])["isError"]
        assert owner("show", second["sandbox_id"])["last_used_at"] is None
        data(tool("rpa_list_workflows", **second))
        assert owner("show", second["sandbox_id"])["last_used_at"].endswith("Z")
        assert owner("dispose", first["sandbox_id"], "--confirm")["status"] == "disposed"
        assert len(owner("list")["sandboxes"]) == 1
        assert tool("rpa_sandbox_status", **first)["isError"]
    finally:
        proc.stdin.close()
        proc.wait(timeout=15)

    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        http_port = probe.getsockname()[1]
    http = DesktopHTTP(port=http_port, remote_url="", workspace=workspace,
                       recordings=workspace / "recordings", python=sys.executable,
                       server=resources / "server/server.py", env={}, replay=False, isolated_root=root_dir)
    try:
        assert http.check() > 0, "The private HTTP listener did not discover tools."
        connection = HTTPConnection("127.0.0.1", http.port, timeout=15)
        headers = {"Authorization": "Bearer " + http.token, "Content-Type": "application/json",
                   "Accept": "application/json, text/event-stream"}

        def http_call(method, status, message=None):
            connection.request(method, "/mcp/default", message, headers=headers)
            reply = connection.getresponse()
            raw = reply.read()
            assert reply.status == status, f"HTTP response {reply.status}; expected {status}"
            return reply, json.loads(raw) if raw else None

        try:
            initialized, response = http_call("POST", 200, request("initialize",
                protocolVersion="2025-11-25", capabilities={}, clientInfo={"name": "Desktop package check", "version": "1"}))
            headers["Mcp-Session-Id"] = initialized.getheader("Mcp-Session-Id")
            headers["MCP-Protocol-Version"] = response["result"]["protocolVersion"]
            http_call("POST", 202, json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}))
            _, response = http_call("POST", 200, request("tools/list"))
            http_tools = {tool["name"] for tool in response["result"]["tools"]}
            assert http_tools.isdisjoint({"rpa_sandbox_create", "rpa_sandbox_dispose"})
            for name, arguments in (("rpa_sandbox_create", {"agent_name": "http-attempt"}),
                                    ("rpa_sandbox_dispose", {**second, "confirm": True})):
                _, response = http_call("POST", 200, request("tools/call", name=name, arguments=arguments))
                assert "error" in response or response.get("result", {}).get("isError")
            _, response = http_call("POST", 200, request("tools/call", name="rpa_sandbox_status", arguments=second))
            data(response["result"])
            _, response = http_call("POST", 200, request("tools/call", name="rpa_sandbox_status",
                arguments={"sandbox_id": second["sandbox_id"], "sandbox_token": first["sandbox_token"]}))
            assert response["result"]["isError"]
            http_call("DELETE", 204)
        finally:
            connection.close()
    finally:
        http.close()
    assert owner("dispose", second["sandbox_id"], "--confirm")["status"] == "disposed"
    assert not owner("list")["sandboxes"]
    print("Packaged private MCP: allocation, explicit remove, native owner controls, reconnect and cross-token denial passed.")
