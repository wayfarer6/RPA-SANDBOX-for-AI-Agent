"""Test a staged desktop using the local launcher and private HTTP gateway (POSIX)."""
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
    from runtime import PROFILE, isolated_root, select, write
    from http_connection import DesktopHTTP
    env = dict(os.environ)
    env.pop("RPA_DESKTOP_MCP_MODE", None)
    profile = select(workspace)
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        profile["mcp_port"] = probe.getsockname()[1]
    profile.update(mcp_mode="isolated", mcp_isolated_token=secrets.token_hex(32))
    write(PROFILE, profile)
    private_env = dict(env, RPA_DESKTOP_MCP_MODE="isolated")
    root_dir = isolated_root()
    assert root_dir.stat().st_mode & 0o777 == 0o700

    def request(method, **params):
        return json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}) + "\n"

    def exchange(message, client_env=private_env):
        reply = subprocess.run([*client, "--mcp"], input=message, text=True,
                               capture_output=True, timeout=30, env=client_env, check=True)
        return json.loads(reply.stdout)["result"]

    def tool(name, **arguments):
        return exchange(request("tools/call", name=name, arguments=arguments))

    def data(result):
        assert not result.get("isError"), "MCP tool rejected the staging check"
        return result.get("structuredContent") or json.loads(result["content"][0]["text"])

    proc = subprocess.Popen([sys.executable, resources / "gateway.py"], env=env,
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        assert proc.stdout.readline().strip() == b"READY"
        assert exchange(request("initialize", protocolVersion="2025-11-25"))["serverInfo"]["name"] == "rpa-sandbox-isolated"
        discovered = {result["name"] for result in exchange(request("tools/list"))["tools"]}
        assert {"rpa_sandbox_create", "rpa_sandbox_dispose", "rpa_sandbox_status"} <= discovered
        assert "rpa_workspace_list" not in discovered
        legacy = subprocess.run([*client, "--mcp"], input=request("tools/list"), text=True,
                                capture_output=True, timeout=30, env=env)
        assert legacy.returncode != 0, "Legacy connector must not enter the private listener."
        agents = [data(tool("rpa_sandbox_create")), data(tool("rpa_sandbox_create"))]
        first, second = ({key: item[key] for key in ("sandbox_id", "sandbox_token")} for item in agents)
        assert UUID(first["sandbox_id"]).version == 4
        assert first["sandbox_id"] != second["sandbox_id"] and first["sandbox_token"] != second["sandbox_token"]
        # Every invocation above uses a fresh stdio process and relay session.
        data(tool("rpa_sandbox_status", **first))
        data(tool("rpa_sandbox_status", **second))
        assert tool("rpa_sandbox_status", sandbox_id=second["sandbox_id"],
                    sandbox_token=first["sandbox_token"])["isError"]
        data(tool("rpa_sandbox_dispose", **first, confirm=True))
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
    finally:
        http.close()
    print("Packaged private MCP mode, fresh stdio reconnect, cross-token denial, disposal and HTTP discovery passed.")
