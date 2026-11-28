"""Exercise the packaged Welcome UI and the real worker from an installed payload."""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import tkinter as tk

resources = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(resources))
with tempfile.TemporaryDirectory() as temp:
    workspace = Path(temp)
    os.environ["RPA_DESKTOP_PROFILE"] = str(workspace / "profile.json")
    from welcome import Welcome
    from runtime import environment, select, settings, write
    select(workspace)
    root = tk.Tk()
    window = Welcome(root)
    root.update()
    assert "Welcome" in root.title() and len(window.pages) == 4
    window.save()
    window.close()
    config = settings(workspace)
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        config["port"] = probe.getsockname()[1]
    write(workspace / "config/desktop.json", config)
    env = environment(workspace, config)
    proc = subprocess.Popen([sys.executable, resources / "gateway.py"], env=env,
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        assert proc.stdout.readline().strip() == b"READY"
        request = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}) + "\n"
        client = sys.argv[2:] or [sys.executable, str(resources / "welcome.py")]
        reply = subprocess.run([*client, "--mcp"], input=request, text=True, capture_output=True,
                               timeout=180, env=env, check=True)
        tools = json.loads(reply.stdout)["result"]["tools"]
        assert any(tool["name"] == "rpa_list_workflows" for tool in tools)
        print(f"Welcome, settings, and MCP enumeration of {len(tools)} tools passed.")
    finally:
        proc.stdin.close()
        proc.wait(timeout=15)
