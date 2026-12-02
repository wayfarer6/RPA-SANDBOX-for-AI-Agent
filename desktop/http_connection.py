"""Desktop controls for the same private HTTP transport as the VPS gateway."""
from hashlib import sha256
from http.client import HTTPConnection
import importlib.util
import json
import os
from pathlib import Path
import secrets
import sys
from threading import Thread
from urllib.parse import urlsplit

transport = Path(__file__).with_name("http_transport.py")
if not transport.is_file():
    transport = Path(__file__).resolve().parents[1] / "vps/gateway.py"
spec = importlib.util.spec_from_file_location("_rpa_http_transport", transport)
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)
Gateway, Profile, origin = module.Gateway, module.Profile, module.origin


def tailscale_origin(value):
    if not value.strip():
        return ""
    valid = origin(value.strip())
    if not (urlsplit(valid).hostname or "").endswith(".ts.net"):
        raise ValueError("Enter the exact HTTPS .ts.net address printed by Tailscale Serve.")
    return valid


class DesktopHTTP:
    def __init__(self, *, port, remote_url, workspace, recordings, python, server, env, replay,
                 isolated_root=None, isolated_engine="docker", isolated_graphics="auto"):
        if os.name != "posix":
            raise ValueError("The built-in HTTP listener requires macOS or Linux. Use a separate VPS gateway on Windows.")
        if type(port) is not int or not 1024 <= port <= 65535:
            raise ValueError("Enter an HTTP port from 1024 to 65535.")
        self.remote_url = tailscale_origin(remote_url)
        self.replay = replay
        self.private_sandboxes = isolated_root is not None
        self.token = secrets.token_urlsafe(32)
        endpoint = {k: v for k, v in env.items() if k in ("RPA_VNC_HOST", "RPA_VNC_PORT", "VNC_PASSWORD")}
        if isolated_root is None:
            profile = Profile(str(python), str(server), str(workspace), str(recordings), endpoint, replay)
        else:
            profile = Profile.isolated(str(python), str(server), isolated_root,
                                       engine=isolated_engine, graphics=isolated_graphics, allow_replay=replay)
        digest = sha256(self.token.encode()).hexdigest()
        self.listener = Gateway(port, {self.remote_url} if self.remote_url else set(),
                                {"default": profile}, {digest: ("default",)},
                                temporary_parent="/tmp" if sys.platform=="darwin" else None)
        self.port = self.listener.server_port
        self.thread = Thread(target=self.listener.serve_forever, kwargs={"poll_interval": .1}, daemon=True)
        self.thread.start()

    @property
    def url(self):
        return (self.remote_url or f"http://127.0.0.1:{self.port}") + "/mcp/default"

    def close(self):
        self.listener.shutdown()
        self.listener.server_close()
        self.thread.join(timeout=3)

    def check(self):
        connection = HTTPConnection("127.0.0.1", self.port, timeout=10)
        headers={"Authorization": "Bearer "+self.token, "Content-Type":"application/json",
                 "Accept":"application/json, text/event-stream"}
        def call(method, status, message=None):
            connection.request(method,"/mcp/default", None if message is None else json.dumps(message),headers=headers)
            response=connection.getresponse()
            body=response.read()
            if response.status != status:
                raise ValueError(f"HTTP connection check returned {response.status}.")
            return response, json.loads(body) if body else None
        try:
            response,result=call("POST",200,{"jsonrpc":"2.0","id":1,"method":"initialize","params":{
                "protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"Desktop check","version":"1"}}})
            if self.private_sandboxes and result["result"]["serverInfo"]["name"] != "rpa-sandbox-isolated":
                raise ValueError("HTTP did not start the private agent sandbox server.")
            headers["Mcp-Session-Id"]=response.getheader("Mcp-Session-Id")
            headers["MCP-Protocol-Version"]=result["result"]["protocolVersion"]
            try:
                call("POST",202,{"jsonrpc":"2.0","method":"notifications/initialized"})
                _, result=call("POST",200,{"jsonrpc":"2.0","id":2,"method":"tools/list"})
                return len(result["result"]["tools"])
            finally:
                call("DELETE",204)
        finally:
            connection.close()
