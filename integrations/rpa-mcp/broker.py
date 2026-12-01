"""One local MCP broker, connection-scoped workspace grants, isolated workers."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import socket
import sys
import threading

from shared_worker import (Worker, Session, endpoint, start_or_connect, locked, MAX_LINE,
                           Connection, deliver_challenge, answer_challenge, AuthenticationError, STARTUP_ENV)


def workspace_id(path):
    return sha256(os.fsencode(Path(path).resolve())).hexdigest()[:16]


def catalog(env):
    raw = env.get("RPA_WORKSPACES")
    entries = json.loads(raw) if raw else []
    if not isinstance(entries, list):
        raise ValueError("RPA_WORKSPACES must be a JSON array.")
    if not entries and (env.get("RPA_WORKSPACE") or env.get("RPA_RECORDINGS_DIR")):
        root = env.get("RPA_WORKSPACE") or str(Path(env["RPA_RECORDINGS_DIR"]).parent)
        entries = [{"path": root, "recordings": env.get("RPA_RECORDINGS_DIR"),
                    "python": env.get("RPA_WORKSPACE_PYTHON") or env.get("RPA_CLIENT_PYTHON"),
                    "env": {k: v for k, v in env.items() if k not in ("RPA_WORKSPACES", "RPA_WORKSPACE_ROOT")}}]
    result = {}
    for item in entries:
        if not isinstance(item, dict) or not isinstance(item.get("path"), str) or not Path(item["path"]).is_absolute():
            raise ValueError("Each workspace must have an absolute path.")
        path = Path(item["path"]).resolve()
        recordings = Path(item.get("recordings") or path / "recordings")
        if not recordings.is_absolute():
            raise ValueError("Recordings paths must be absolute.")
        extra = item.get("env", {})
        if not isinstance(extra, dict) or any(not isinstance(k, str) or not isinstance(v, str)
                                             or "=" in k or "\0" in k + v for k, v in extra.items()):
            raise ValueError("Workspace environment must contain string values.")
        result[workspace_id(path)] = {"path": str(path), "recordings": str(recordings.resolve()),
                                      "python": item.get("python") or env.get("RPA_CLIENT_PYTHON") or sys.executable,
                                      "env": extra}
    return result


def tools():
    import server as api
    entries = deepcopy(api.PERSONAL_TOOLS)
    for entry in entries:
        entry["inputSchema"]["properties"]["workspace_id"] = {
            "type": "string", "description": "Workspace ID from rpa_workspace_list; defaults to this connection's attached workspace."}
    entries += [
        api.tool("rpa_workspace_list", "List workspaces granted to this MCP connection."),
        api.tool("rpa_workspace_attach", "Select the default workspace for this connection only.",
                 {"workspace_id": api.STRING}, ("workspace_id",)),
        api.tool("rpa_workspace_detach", "Clear this connection's default workspace without stopping other agents or containers."),
        api.tool("rpa_workspace_status", "Inspect a workspace worker and its shared OCR service.", {"workspace_id": api.STRING}),
        api.tool("rpa_workspace_create", "Create a child workspace under the host-configured workspace root and grant it to this connection.",
                 {"name": api.STRING}, ("name",), read_only=False),
    ]
    return entries


def result(data):
    return {"result": {"content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False)}], "isError": False}}


class WorkspaceTransportError(RuntimeError):
    """The workspace worker failed to deliver a valid response."""


class WorkspaceConnection:
    def __init__(self, entry, env, version, ocr_python, broker):
        root = Path(entry["path"])
        root.mkdir(parents=True, exist_ok=True)
        Path(entry["recordings"]).mkdir(parents=True, exist_ok=True)
        interpreter = entry["python"]
        if os.name == "nt":
            # Run setup outside the broker process; never mutate its process-wide environment.
            import subprocess
            prepared = subprocess.run([interpreter, "-B", str(Path(__file__).with_name("python_environment.py")),
                                       "--prepare", str(root)], capture_output=True, text=True)
            if prepared.returncode:
                raise RuntimeError(prepared.stderr.strip())
            interpreter = prepared.stdout.strip()
        safe = STARTUP_ENV | {"lang", "lc_all", "display", "xauthority", "wayland_display",
                              "xdg_runtime_dir", "http_proxy", "https_proxy", "no_proxy", "rpa_replay_timeout"}
        process_env = {key: value for key, value in env.items() if key.lower() in safe}
        process_env.update(entry["env"])
        process_env.update(RPA_WORKSPACE=str(root), RPA_RECORDINGS_DIR=entry["recordings"],
                           RPA_SHARED_OCR="1", RPA_OCR_PYTHON=ocr_python or interpreter)
        import shutil
        interpreter = os.path.abspath(shutil.which(interpreter) or interpreter)
        with broker.dispatch_lock:
            previous = broker.workspace_python.get(str(root))
            if previous is not None and previous != interpreter:
                raise ValueError("This workspace already has a worker with a different interpreter. Use its configured workspace Python.")
            broker.workspace_python[str(root)] = interpreter
        path = endpoint(workspace=str(root))
        self.socket = start_or_connect(path, interpreter=interpreter,
                                       environment={"RPA_SHARED_OCR": "1", "RPA_OCR_PYTHON": ocr_python or interpreter,
                                                    "RPA_WORKSPACE": str(root)})
        try:
            self.socket.sendall(json.dumps({"env": process_env, "version": version}).encode() + b"\n")
            if self.socket.recv(1) != b"R":
                raise WorkspaceTransportError("Workspace worker rejected the connection.")
            self.reader = self.socket.makefile("rb")
        except (OSError, RuntimeError):
            self.socket.close()
            raise
        self.lock = threading.Lock()

    def call(self, request):
        with self.lock:
            try:
                self.socket.sendall(json.dumps(request, ensure_ascii=True).encode() + b"\n")
                if "id" not in request:
                    return None
                line = self.reader.readline(MAX_LINE + 1)
                if len(line) > MAX_LINE:
                    raise WorkspaceTransportError("Workspace worker response exceeded the limit.")
                if not line or not line.endswith(b"\n"):
                    raise WorkspaceTransportError("Workspace worker returned an incomplete response.")
                response = json.loads(line)
            except (OSError, ValueError) as exc:
                raise WorkspaceTransportError("Workspace worker transport failed.") from exc
            if (not isinstance(response, dict) or response.get("jsonrpc") != "2.0"
                    or "id" not in response or response["id"] != request["id"]):
                raise WorkspaceTransportError("Workspace worker returned an invalid response.")
            response.pop("jsonrpc")
            response.pop("id")
            return response

    def close(self):
        self.reader.close()
        self.socket.close()


class BrokerSession(Session):
    def handle(self):
        if self.server.authkey:
            try:
                with Connection(self.request.dup().detach()) as channel:
                    deliver_challenge(channel, self.server.authkey)
                    answer_challenge(channel, self.server.authkey)
            except (OSError, EOFError, AuthenticationError):
                return
        self.request.settimeout(10)
        try:
            line = self.rfile.readline(MAX_LINE + 1)
            if len(line) > MAX_LINE:
                return
            header = json.loads(line)
            self.env, self.version = header["env"], header["version"]
            if not isinstance(self.env, dict) or not isinstance(self.version, str) or any(
                not isinstance(k, str) or not isinstance(v, str) or not k or "=" in k or "\0" in k + v
                for k, v in self.env.items()):
                return
            self.entries = catalog(self.env)
        except (ValueError, TypeError, KeyError):
            return
        self.default = workspace_id(self.env["RPA_WORKSPACE"]) if self.env.get("RPA_WORKSPACE") else next(iter(self.entries), None)
        if self.default not in self.entries:
            self.default = next(iter(self.entries), None)
        self.clients, self.client_locks = {}, {}
        self.state_lock, self.reply_lock = threading.Lock(), threading.Lock()
        self.connection_slots = threading.BoundedSemaphore(32)
        self.request.sendall(b"R")
        self.request.settimeout(None)
        try:
            with ThreadPoolExecutor(max_workers=8) as pool:
                while line := self.rfile.readline(MAX_LINE + 1):
                    if len(line) > MAX_LINE:
                        break
                    try:
                        request = json.loads(line)
                    except ValueError:
                        self.safe_reply(None, {"error": {"code": -32700, "message": "Parse error"}})
                        continue
                    # Session selection operations are barriers; explicit workspace requests run concurrently.
                    params = request.get("params") if isinstance(request, dict) else None
                    name = params.get("name") if isinstance(params, dict) else None
                    if name in ("rpa_workspace_create", "rpa_workspace_attach", "rpa_workspace_detach"):
                        self.respond(request)
                    else:
                        with self.state_lock:
                            selected = self.default
                        self.connection_slots.acquire()
                        pool.submit(self.respond, request, selected, True)
        finally:
            for client in self.clients.values():
                client.close()

    def safe_reply(self, identifier, response):
        with self.reply_lock:
            try:
                self.reply(identifier, response)
            except OSError:
                pass

    def respond(self, request, selected=None, release=False):
        try:
            if not isinstance(request, dict) or request.get("jsonrpc") != "2.0":
                self.safe_reply(None, {"error": {"code": -32600, "message": "Invalid request"}})
                return
            if "id" not in request:
                return
            try:
                response = self.route(request, selected)
            except (ValueError, OSError, RuntimeError, KeyError, TypeError) as exc:
                response = {"result": {"content": [{"type": "text", "text": str(exc)}], "isError": True}}
            import server as api
            params = request.get("params")
            meta = params.get("_meta", {}) if isinstance(params, dict) else {}
            if isinstance(meta, dict) and meta.get(api.PROTOCOL_KEY) == api.MODERN_PROTOCOL and "result" in response:
                response["result"].update(resultType="complete", _meta={api.SERVER_INFO_KEY: {"name": "rpa-sandbox", "version": self.version}})
            self.safe_reply(request["id"], response)
        finally:
            if release:
                self.connection_slots.release()

    def client(self, identifier):
        with self.state_lock:
            if identifier not in self.entries:
                raise ValueError("Workspace is not granted to this MCP connection. Use rpa_workspace_list.")
            entry = self.entries[identifier]
            guard = self.client_locks.setdefault(identifier, threading.Lock())
        with guard:
            if identifier not in self.clients:
                ocr_python = self.env.get("RPA_OCR_PYTHON")
                self.clients[identifier] = WorkspaceConnection(entry, self.env, self.version, ocr_python, self.server)
            return self.clients[identifier]

    def route(self, request, selected):
        import server as api
        validation = api.dispatch({**request, "method": "rpa/validate"})
        if validation.get("error", {}).get("code") != -32601:
            return validation
        method = request.get("method")
        if method == "tools/list":
            return {"result": {"tools": tools()}}
        if method != "tools/call":
            response = deepcopy(api.dispatch(request))
            if method == "initialize" and "result" in response:
                response["result"]["serverInfo"]["version"] = self.version
                response["result"]["instructions"] += " Use rpa_workspace_list and workspace_id to route concurrent agents to their own workspace."
            return response
        params = request.get("params", {})
        name, arguments = params.get("name"), params.get("arguments", {})
        if not isinstance(arguments, dict):
            raise ValueError("Tool arguments must be an object.")
        definition = next((t for t in tools() if t["name"] == name), None)
        if definition is None or arguments.keys() - definition["inputSchema"]["properties"].keys() or set(definition["inputSchema"]["required"]) - arguments.keys():
            raise ValueError("Arguments do not match the tool schema.")
        with self.state_lock:
            if name == "rpa_workspace_list":
                return result({"broker_pid": os.getpid(), "attached": self.default, "workspaces": [
                    {"workspace_id": key, "path": item["path"], "recordings": item["recordings"], "python": item["python"]}
                    for key, item in self.entries.items()]})
            if name == "rpa_workspace_attach":
                identifier = arguments["workspace_id"]
                if identifier not in self.entries:
                    raise ValueError("Workspace is not granted to this MCP connection.")
                self.default = identifier
                return result({"attached": identifier})
            if name == "rpa_workspace_detach":
                self.default = None
                return result({"attached": None})
            if name == "rpa_workspace_create":
                label = arguments["name"]
                if not isinstance(label, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", label):
                    raise ValueError("Use a simple workspace name with letters, numbers, hyphens or underscores.")
                root = self.env.get("RPA_WORKSPACE_ROOT")
                if not root:
                    if not self.env.get("RPA_WORKSPACE"):
                        raise ValueError("The MCP host must configure RPA_WORKSPACE_ROOT before creating workspaces.")
                    root = str(Path(self.env["RPA_WORKSPACE"]) / "agents")
                if not Path(root).is_absolute():
                    raise ValueError("RPA_WORKSPACE_ROOT must be absolute.")
                path = (Path(root).resolve() / label).resolve()
                if path.parent != Path(root).resolve():
                    raise ValueError("Workspace must remain under its configured root.")
                identifier = workspace_id(path)
                if identifier not in self.entries:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.mkdir(exist_ok=False)
                self.entries.setdefault(identifier, {"path": str(path), "recordings": str(path / "recordings"),
                                                     "python": self.env.get("RPA_CLIENT_PYTHON") or sys.executable, "env": {}})
                return result({"workspace_id": identifier, "path": str(path)})
        identifier = arguments.get("workspace_id", selected)
        if not isinstance(identifier, str):
            raise ValueError("Attach a workspace or supply workspace_id from rpa_workspace_list.")
        client = self.client(identifier)
        if name == "rpa_workspace_status":
            status = client.call({"jsonrpc": "2.0", "id": request["id"], "method": "rpa/internal/status"})
            return result({"workspace_id": identifier, "broker_pid": os.getpid(), **status.get("result", {})})
        forwarded = deepcopy(request)
        forwarded["params"]["arguments"] = {k: v for k, v in arguments.items() if k != "workspace_id"}
        return client.call(forwarded)


def broker_bridge(version):
    env = dict(os.environ, RPA_CLIENT_PYTHON=sys.executable)
    path = endpoint(scope="broker")
    client = start_or_connect(path, entrypoint=Path(__file__).resolve())
    with client:
        client.sendall(json.dumps({"version": version, "env": env}).encode() + b"\n")
        if client.recv(1) != b"R":
            raise RuntimeError("MCP broker rejected the workspace configuration.")
        def forward():
            try:
                for line in sys.stdin.buffer:
                    client.sendall(line)
            except OSError:
                pass
            finally:
                try:
                    client.shutdown(socket.SHUT_WR)
                except OSError:
                    pass
        threading.Thread(target=forward, daemon=True).start()
        with client.makefile("rb") as replies:
            for line in replies:
                sys.stdout.buffer.write(line)
                sys.stdout.buffer.flush()
    return 0


def serve(path):
    with locked(path.with_suffix(".worker")):
        path.unlink(missing_ok=True)
        try:
            with Worker(path, None) as broker:
                broker.RequestHandlerClass = BrokerSession
                broker.workspace_python = {}
                while not broker.idle():
                    broker.handle_request()
        finally:
            path.unlink(missing_ok=True)


if __name__ == "__main__":
    serve(Path(sys.argv[2]))
