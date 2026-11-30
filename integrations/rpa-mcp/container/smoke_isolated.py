"""Test the isolated flow through the packaged private Unix socket."""
from contextlib import contextmanager
from datetime import datetime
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
            instructions = initial["result"]["instructions"]
            assert "RPA_SANDBOX_TOKEN_<AGENT_KEY>" in instructions
            assert "RPA_SANDBOX_ID_<AGENT_KEY>" in instructions
            assert "never overwrite" in instructions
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


def check(path, root, compose_command):
    def owner(*args, allowed=True):
        completed = subprocess.run([
            *compose_command, "exec", "-T", "mcp", "python3", "/bundle/server/isolated.py",
            "--root", root, *args,
        ], capture_output=True, text=True, timeout=60)
        assert (completed.returncode == 0) is allowed, "Unexpected local owner operation result"
        return json.loads(completed.stdout) if allowed else None

    def create(name):
        result = owner("create", "--", name)
        assert "sandbox_token" not in result, "Local create must not print the token"
        identifier = result["sandbox_id"]
        assert uuid.UUID(identifier).version == 4 and result["agent_name"] == name
        result = owner("show", identifier, "--include-token")
        secret = result["sandbox_token"]
        assert len(secret) == 43 and result["sandbox_id"] == identifier
        return {"sandbox_id": identifier, "sandbox_token": secret}

    first = create("First smoke agent")
    with connection(path) as (call, tool):
        entries = {entry["name"]: entry for entry in call("tools/list")["result"]["tools"]}
        assert {"rpa_sandbox_status", "rpa_sandbox_start", "rpa_sandbox_stop", "rpa_sandbox_remove"} <= entries.keys()
        assert not {"rpa_sandbox_create", "rpa_sandbox_dispose", "rpa_sandbox_remover", "rpa_workspace_list"} & entries.keys()
        assert call("resources/read", uri="skill://rpa-sandbox/SKILL.md")["result"]["contents"][0]["text"]
        assert set(entries["rpa_list_workflows"]["inputSchema"]["required"]) >= {"sandbox_id", "sandbox_token"}
        tool("rpa_list_workflows", allowed=False)
        tool("rpa_sandbox_status", {"sandbox_id": "../../default", "sandbox_token": "not-a-token"}, allowed=False)
        tool("rpa_sandbox_create", {"agent_name": "remote create must fail"}, allowed=False)
        tool("rpa_sandbox_dispose", {**first, "confirm": True}, allowed=False)
        tool("rpa_sandbox_remover", {**first, "confirm": True}, allowed=False)
        allocated = tool("rpa_sandbox_start", {"action": "allocate", "agent_name": "두 번째 테스트 에이전트",
                                                "sandbox_name": "Second smoke sandbox"})
        assert uuid.UUID(allocated["sandbox_id"]).version == 4 and len(allocated["sandbox_token"]) == 43
        assert allocated["sandbox_name"] == "Second smoke sandbox"
        info = owner("show", allocated["sandbox_id"])
        assert "sandbox_token" not in info and info["sandbox_name"] == "Second smoke sandbox"
        assert datetime.strptime(info["created_at"], "%Y-%m-%dT%H:%M:%SZ") and info["last_used_at"] is None
        second = {key: allocated[key] for key in ("sandbox_id", "sandbox_token")}
        assert first["sandbox_id"] != second["sandbox_id"] and first["sandbox_token"] != second["sandbox_token"]
        assert tool("rpa_sandbox_status", first)["status"] == "not_created"
        assert tool("rpa_sandbox_status", second)["status"] == "not_created"
        tool("rpa_sandbox_stop", {**first, "action": "dispose", "confirm": True}, allowed=False)
        tool("rpa_sandbox_remove", {"confirm": True, "sandbox_id": first["sandbox_id"],
                                   "sandbox_token": second["sandbox_token"]}, allowed=False)
        tool("rpa_sandbox_remove", {**second, "confirm": False}, allowed=False)
        tool("rpa_create_collection", {**first, "title": "First sandbox only"})
        tool("rpa_list_collections", {**first, "sandbox_token": second["sandbox_token"]}, allowed=False)
        assert tool("rpa_list_collections", second)["collections"] == []
        assert datetime.strptime(owner("show", second["sandbox_id"])["last_used_at"], "%Y-%m-%dT%H:%M:%SZ")
        tool("rpa_sandbox_stop", first)
        assert tool("rpa_list_collections", first)["collections"][0]["title"] == "First sandbox only"

    subprocess.run([*compose_command, "restart", "mcp"], check=True, timeout=60)
    with connection(path) as (_, tool):
        assert [row["title"] for row in tool("rpa_list_collections", first)["collections"]] == ["First sandbox only"]
        owner("dispose", first["sandbox_id"], allowed=False)
        owner("dispose", first["sandbox_id"], "--confirm")
        tool("rpa_sandbox_status", first, allowed=False)
        assert tool("rpa_list_collections", second)["collections"] == []
        tool("rpa_sandbox_remove", {**second, "confirm": True})
        tool("rpa_sandbox_status", second, allowed=False)
    print("Owner and agent lifecycle, stop preservation, token isolation, reconnect, and revocation: OK")


if __name__ == "__main__":
    check(Path(sys.argv[1]), sys.argv[2], sys.argv[3:])
