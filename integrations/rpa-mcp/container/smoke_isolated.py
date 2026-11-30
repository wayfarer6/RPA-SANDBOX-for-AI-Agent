"""Test the isolated flow through the packaged private Unix socket."""
from contextlib import contextmanager
import json
from pathlib import Path
import socket
import subprocess
import sys
import time
import uuid


@contextmanager
def connection(path):
    with socket.socket(socket.AF_UNIX) as client:
        deadline = time.monotonic() + 30
        while True:
            try:
                client.connect(str(path))
                break
            except (FileNotFoundError, ConnectionRefusedError):
                if time.monotonic() >= deadline:
                    raise
                time.sleep(0.25)
        client.settimeout(25)
        with client.makefile("rb") as stream:
            counter = 0

            def call(method, **params):
                nonlocal counter
                counter += 1
                request = dict(jsonrpc="2.0", id=counter, method=method, params=params)
                client.sendall((json.dumps(request) + "\n").encode())
                response = json.loads(stream.readline())
                assert response.get("id") == counter, "Unexpected MCP response ID"
                return response

            initial = call(
                "initialize", protocolVersion="2025-03-26",
                clientInfo={"name": "container-isolation-smoke", "version": "1"}, capabilities={},
            )
            assert initial["result"]["serverInfo"]["name"] == "rpa-sandbox-isolated"
            client.sendall(b'{"jsonrpc":"2.0","method":"notifications/initialized"}\n')

            def tool(name, arguments=None, *, allowed=True):
                response = call("tools/call", name=name, arguments=arguments or {})
                result = response.get("result", {})
                ok = "result" in response and not result.get("isError", False)
                assert ok is allowed, f"Unexpected authorization outcome for {name}"
                if allowed:
                    return json.loads(result["content"][0]["text"])
                return response

            yield call, tool


def check(path, restart):
    with connection(path) as (call, tool):
        entries = {entry["name"]: entry for entry in call("tools/list")["result"]["tools"]}
        assert {"rpa_sandbox_create", "rpa_sandbox_dispose"} <= entries.keys()
        assert "rpa_workspace_list" not in entries
        assert call("resources/read", uri="skill://rpa-sandbox/SKILL.md")["result"]["contents"][0]["text"]
        assert set(entries["rpa_list_workflows"]["inputSchema"]["required"]) >= {"sandbox_id", "sandbox_token"}
        tool("rpa_list_workflows", allowed=False)
        tool("rpa_list_workflows", {"sandbox_id": "../../default", "sandbox_token": "not-a-token"}, allowed=False)

        def create(name):
            result = tool("rpa_sandbox_create", {"agent_name": name})
            identifier, secret = result["sandbox_id"], result["sandbox_token"]
            assert uuid.UUID(identifier).version == 4 and len(secret) >= 32
            return {"sandbox_id": identifier, "sandbox_token": secret}

        tool("rpa_sandbox_create", allowed=False)
        first, second = create("First smoke agent"), create("두 번째 테스트 에이전트")
        assert first["sandbox_id"] != second["sandbox_id"] and first["sandbox_token"] != second["sandbox_token"]
        assert tool("rpa_sandbox_status", first)["status"] == "not_created"
        tool("rpa_create_collection", {**first, "title": "First sandbox only"})
        tool("rpa_list_collections", {**first, "sandbox_token": second["sandbox_token"]}, allowed=False)
        assert tool("rpa_list_collections", second)["collections"] == []

    if restart:
        subprocess.run(restart, check=True, timeout=60)
    with connection(path) as (_, tool):
        assert [row["title"] for row in tool("rpa_list_collections", first)["collections"]] == ["First sandbox only"]
        tool("rpa_sandbox_dispose", {**first, "confirm": False}, allowed=False)
        tool("rpa_sandbox_dispose", {**first, "confirm": True})
        tool("rpa_list_workflows", first, allowed=False)
        assert tool("rpa_list_collections", second)["collections"] == []
        tool("rpa_sandbox_dispose", {**second, "confirm": True})
    print("Isolated MCP UUIDs, cross-sandbox denial, reconnect persistence and disposal: OK")


if __name__ == "__main__":
    check(Path(sys.argv[1]), sys.argv[2:])
