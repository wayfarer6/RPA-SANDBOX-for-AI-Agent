"""Verify MCP initialization and list tools without allocating or starting a sandbox."""
import argparse
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("endpoint")
    p.add_argument("token_file", type=Path)
    p.add_argument("--isolated", action="store_true", help="Require the isolated MCP handshake and lifecycle schemas.")
    args=p.parse_args()
    parsed=urlsplit(args.endpoint)
    if ((parsed.scheme != "https" and not (parsed.scheme=="http" and parsed.hostname=="127.0.0.1"))
            or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment
            or not parsed.path.startswith("/mcp/")):
        p.error("Use a full HTTPS MCP route or a loopback-only HTTP route.")
    if args.token_file.stat().st_mode & 0o077:
        p.error("Token file permissions must be private.")
    token=args.token_file.read_text().strip()
    opener=build_opener(NoRedirect(), ProxyHandler({}))
    metadata={"Authorization":"Bearer "+token,"Accept":"application/json, text/event-stream"}

    def rpc(method, id=None, params=None):
        obj={"jsonrpc":"2.0","method":method}
        if id is not None:
            obj["id"]=id
        if params is not None:
            obj["params"]=params
        req=Request(args.endpoint,data=json.dumps(obj).encode(),method="POST",
                    headers={**metadata,"Content-Type":"application/json"})
        with opener.open(req, timeout=30) as res:
            body=res.read(2*1024*1024)
            if id is None:
                if res.status!=202:
                    raise RuntimeError("Initialized notification was not accepted.")
                return None,res.headers
            value=json.loads(body)
            if "result" not in value:
                raise RuntimeError(f"{method} did not return a result.")
            return value["result"],res.headers

    result,heads=rpc("initialize",1,{"protocolVersion":"2025-11-25","capabilities":{},
                                     "clientInfo":{"name":"rpa-vps-smoke","version":"1"}})
    session=heads.get("Mcp-Session-Id")
    if not session:
        raise RuntimeError("Server did not return an MCP session ID.")
    metadata["Mcp-Session-Id"]=session
    metadata["MCP-Protocol-Version"]=result["protocolVersion"]
    isolated = result.get("serverInfo", {}).get("name") == "rpa-sandbox-isolated"
    try:
        if args.isolated and not isolated:
            raise RuntimeError("Expected an isolated MCP profile.")
        rpc("notifications/initialized")
        result,_=rpc("tools/list",2)
        tools={item["name"]: item["inputSchema"] for item in result["tools"]}
        names = tools.keys()
        if "rpa_list_workflows" not in names:
            raise RuntimeError("Expected RPA discovery tool was not advertised.")
        if isolated:
            schema = tools.get("rpa_sandbox_status", {})
            if not {"sandbox_id", "sandbox_token"} <= set(schema.get("required", [])):
                raise RuntimeError("The isolated sandbox status tool does not require sandbox credentials.")
            remove = tools.get("rpa_sandbox_remove", {})
            if not {"sandbox_id", "sandbox_token", "confirm"} <= set(remove.get("required", [])):
                raise RuntimeError("The sandbox removal tool does not require credentials and confirmation.")
            if {"rpa_sandbox_create", "rpa_sandbox_dispose"} & names:
                raise RuntimeError("The MCP connection must not advertise legacy sandbox operation names.")
        print(f"MCP initialize and tools/list: OK ({len(names)} tools; no sandbox created or workflow executed)")
    finally:
        with opener.open(Request(args.endpoint,headers=metadata,method="DELETE"),timeout=15):
            pass


if __name__=="__main__":
    try:
        main()
    except HTTPError as error:
        raise SystemExit(f"MCP request failed with HTTP {error.code} (redirects are not followed).")
