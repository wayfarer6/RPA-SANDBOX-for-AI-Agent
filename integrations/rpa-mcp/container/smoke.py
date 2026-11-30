"""Exercise the packaged MCP over its private Unix socket without replaying anything."""
import json
import pathlib
import socket
import stat
import sys
import time


def check(path):
    with socket.socket(socket.AF_UNIX) as client:
        deadline = time.monotonic() + 30
        while True:
            try:
                client.connect(str(path))
                break
            except (FileNotFoundError, ConnectionRefusedError):
                if time.monotonic() >= deadline:
                    raise
                time.sleep(0.3)
        assert stat.S_IMODE(path.stat().st_mode) == 0o600, "MCP socket must be private (0600)"
        client.settimeout(20)
        with client.makefile("rb") as stream:
            def call(id, method, params=None):
                message = dict(jsonrpc="2.0", method=method, params=params or {})
                if id is not None:
                    message["id"] = id
                client.sendall((json.dumps(message) + "\n").encode())
                if id is None:
                    return None
                response = json.loads(stream.readline())
                assert response.get("id") == id and "result" in response, response
                return response["result"]

            result = call(1, "initialize", {
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": {"name": "container-smoke", "version": "1"},
            })
            assert result["serverInfo"]["name"] == "rpa-sandbox", result
            call(None, "notifications/initialized")
            tools = {item["name"] for item in call(2, "tools/list")["tools"]}
            assert {"rpa_sandbox_status", "rpa_sandbox_start", "rpa_list_workflows"} <= tools, tools
            result = call(3, "tools/call", {"name": "rpa_list_workflows", "arguments": {}})
            assert not result.get("isError"), result
            result = call(4, "resources/read", {"uri": "skill://rpa-sandbox/SKILL.md"})
            assert result["contents"][0]["text"], result
            print(f"MCP initialize, {len(tools)} tools, workflow listing and bundled skill: OK")


if __name__ == "__main__":
    check(pathlib.Path(sys.argv[1]))
