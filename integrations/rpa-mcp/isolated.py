"""Private, capability-scoped sandboxes on one POSIX MCP endpoint."""
import argparse
from copy import deepcopy
from hashlib import sha256
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import stat
import sys
import threading
import unicodedata
from uuid import uuid4

import server as api
from broker import WorkspaceConnection
from sandbox_runtime import manage, write_json
from shared_worker import MAX_LINE, locked, request_environment

UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}")
TOKEN = re.compile(r"[A-Za-z0-9_-]{43}")
CREATE = "rpa_sandbox_create"
DISPOSE = "rpa_sandbox_dispose"
GUIDE = api.PROMPT_NAME
DENIED = "Invalid or expired sandbox credentials."
INSTRUCTIONS = (
    "For a new sandbox call rpa_sandbox_create once with your agent_name display label, then save the returned sandbox_id "
    "and sandbox_token in your host's protected agent credential store, never in chat or logs. "
    "For every later sandbox tool call, including after reconnecting, use that same pair. "
    "Call rpa_sandbox_start only when a desktop is needed. Stop preserves the sandbox; "
    "rpa_sandbox_dispose (confirm=true) removes its desktop and data and invalidates the token. "
    "If protected storage is unavailable, ask the operator before creating a sandbox."
)
AUTH = {
    "sandbox_id": {"type": "string", "pattern": UUID.pattern, "description": "The sandbox UUID saved at creation."},
    "sandbox_token": {"type": "string", "pattern": TOKEN.pattern, "writeOnly": True,
                      "description": "Retrieve this sandbox's private token from protected agent storage."},
}


def definitions():
    entries = deepcopy([t for t in api.TOOLS if t["name"] != "rpa_record_credential"])
    for entry in entries:
        name = entry["name"]
        if name == GUIDE:
            continue
        schema = entry["inputSchema"]
        if name == "rpa_sandbox_start":
            schema["properties"].clear()
        if name == "rpa_record_start":
            schema["properties"].pop("browser", None)
        schema["properties"].update(AUTH)
        schema["required"].extend(AUTH)
    create = api.tool(CREATE, "Allocate a new private sandbox UUID and return its token once. The desktop is not started yet.",
                      {"agent_name": {"type": "string", "minLength": 1, "maxLength": 80,
                                      "description": "Your display name in the operator's sandbox list; not an authentication identity."}},
                      ("agent_name",), read_only=False)
    dispose = api.tool(DISPOSE, "Permanently delete this sandbox, desktop and recordings; revoke its token.",
                       {**AUTH, "confirm": {"type": "boolean", "const": True}}, (*AUTH, "confirm"), read_only=False)
    dispose["annotations"]["destructiveHint"] = True
    return {entry["name"]: entry for entry in [create, dispose, *entries]}


def tool_result(data, failed=False):
    return {"result": {"content": [{"type": "text", "text": json.dumps(data)}], "isError": failed}}


def private_dir(path):
    path.mkdir(parents=True, mode=0o700, exist_ok=True)
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError("The isolated sandbox state directory must be private (0700) and owned by the MCP user.")
    return path


def read_private_json(path, *, max_size=4096):
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    with os.fdopen(os.open(path, flags), encoding="utf-8") as file:
        info = os.fstat(file.fileno())
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or info.st_mode & 0o077 or info.st_nlink != 1 or info.st_size > max_size):
            raise ValueError("Sandbox file is not private or valid.")
        return json.load(file)


class Isolated:
    def __init__(self, env, version):
        if os.name != "posix":
            raise ValueError("Isolated MCP requires Linux or macOS.")
        supplied = Path(env["RPA_ISOLATED_ROOT"])
        if not supplied.is_absolute() or supplied.resolve() != supplied:
            raise ValueError("RPA_ISOLATED_ROOT must be an absolute path without symlinks.")
        self.engine = env.get("RPA_ISOLATED_ENGINE", "docker")
        if self.engine not in ("docker", "podman"):
            raise ValueError("Choose docker or podman for RPA_ISOLATED_ENGINE.")
        self.limit = int(env.get("RPA_ISOLATED_LIMIT", "8"))
        if not 1 <= self.limit <= 128:
            raise ValueError("RPA_ISOLATED_LIMIT must be between 1 and 128.")
        self.root = private_dir(supplied)
        self.workspaces = private_dir(self.root / "sandboxes")
        self.locks = private_dir(self.root / "locks")
        self.vault = private_dir(self.root / "operator-tokens")
        self.version = version
        # Do not inherit the operator's workspace, VNC target, or workflow secrets.
        self.env = {key: value for key, value in env.items() if key in (
            "PATH", "HOME", "TMPDIR", "LANG", "LC_ALL", "DOCKER_HOST", "CONTAINER_HOST",
            "XDG_RUNTIME_DIR", "RPA_REPLAY_TIMEOUT")}
        self.engine_env = {key: value for key, value in self.env.items()
                           if key in ("DOCKER_HOST", "CONTAINER_HOST", "XDG_RUNTIME_DIR")}
        self.defs = definitions()
        self.clients = {}
        self.dispatch_lock = threading.Lock()
        self.workspace_python = {}

    def create(self, name):
        if not isinstance(name, str) or not 1 <= len(name) <= 80 or any(
                unicodedata.category(char)[0] == "C" or unicodedata.category(char) in ("Zl", "Zp")
                for char in name):
            raise ValueError("Provide a visible agent_name of 1–80 characters, without control characters.")
        name = unicodedata.normalize("NFC", name).strip()
        if not name:
            raise ValueError("Provide a non-empty agent_name.")
        with locked(self.locks / "allocate"):
            if sum(1 for path in self.workspaces.iterdir() if UUID.fullmatch(path.name)) >= self.limit:
                raise ValueError("Sandbox capacity reached. Dispose an unused sandbox or contact the operator.")
            identifier, token = str(uuid4()), secrets.token_urlsafe(32)
            root = self.workspaces / identifier
            staging = private_dir(self.workspaces / (".alloc-" + identifier))
            try:
                (staging / "recordings").mkdir(mode=0o700)
                write_json(staging / "capability.json", {"sha256": sha256(token.encode()).hexdigest(), "engine": self.engine})
                write_json(staging / "identity.json", {"sandbox_id": identifier, "agent_name": name})
                escrow = self.vault / (identifier + ".json")
                write_json(escrow, {"sandbox_token": token})
                try:
                    staging.rename(root)
                except OSError:
                    escrow.unlink(missing_ok=True)
                    raise
            finally:
                if staging.exists():
                    shutil.rmtree(staging)
            return tool_result({"sandbox_id": identifier, "sandbox_token": token, "agent_name": name, "status": "not_created"})

    def authenticate(self, root, token):
        try:
            data = read_private_json(root / "capability.json")
            digest, engine = data["sha256"], data["engine"]
            if engine not in ("docker", "podman") or not hmac.compare_digest(digest, sha256(token.encode()).hexdigest()):
                raise ValueError(DENIED)
            return engine
        except (OSError, ValueError, TypeError, KeyError):
            raise ValueError(DENIED) from None

    def client(self, root, engine):
        if root not in self.clients:
            self.clients[root] = WorkspaceConnection({
                "path": str(root), "recordings": str(root / "recordings"), "python": sys.executable,
                "env": {**self.engine_env, "RPA_ISOLATED_WORKER": "1", "RPA_ISOLATED_ENGINE": engine},
            }, self.env, self.version, None, self)
        return self.clients[root]

    def dispose(self, root, engine, request):
        worker = self.client(root, engine)
        busy = worker.call({"jsonrpc": "2.0", "id": request["id"], "method": "rpa/internal/recording"})
        if busy.get("result", {}).get("active") is not False:
            raise ValueError("Stop the active recording before disposing of the sandbox.")
        with request_environment(self.env):
            manage(root, "dispose", engine=engine)
        self.clients.pop(root).close()
        # Atomically revoke the original UUID before removing files. A failed removal
        # leaves only operator-cleanable private data, never a usable capability.
        trash = self.root / (".disposed-" + root.name)
        root.rename(trash)
        try:
            (self.vault / (root.name + ".json")).unlink(missing_ok=True)
            shutil.rmtree(trash)
        except OSError:
            return tool_result({"sandbox_id": root.name, "status": "disposed", "cleanup_pending": True})
        return tool_result({"sandbox_id": root.name, "status": "disposed"})

    def dispatch(self, request):
        # Reuse protocol validation without dispatching arbitrary worker/admin methods.
        if not isinstance(request, dict) or "id" not in request:
            return None
        method = request.get("method")
        if method in ("initialize", "ping", "server/discover", "tools/list") or (
                isinstance(method, str) and method.startswith(("resources/", "prompts/", "skills/"))):
            response = deepcopy(api.dispatch(request))
            result = response.get("result")
            if result is not None:
                if method in ("initialize", "server/discover"):
                    if "serverInfo" in result:
                        result["serverInfo"].update(name="rpa-sandbox-isolated", version=self.version)
                    result["instructions"] = INSTRUCTIONS
                if method == "tools/list":
                    result["tools"] = list(self.defs.values())
            return response
        validated = api.dispatch({**request, "method": "rpa/isolation_validate"})
        if validated.get("error", {}).get("code") != -32601 or method != "tools/call":
            return validated
        params = request.get("params", {})
        name, args = params.get("name"), params.get("arguments", {})
        try:
            entry = self.defs.get(name) if isinstance(name, str) else None
            if not entry:
                raise ValueError("Unknown tool.")
            schema = entry["inputSchema"]
            if not isinstance(args, dict) or args.keys() - schema["properties"].keys():
                raise ValueError("Arguments do not match the tool schema.")
            if name == CREATE:
                response = self.create(args.get("agent_name"))
            elif name == GUIDE:
                response = tool_result({"isolation": INSTRUCTIONS, "guide": api.skill_contents()[0]})
            else:
                values = dict(args)
                identifier, token = values.pop("sandbox_id", None), values.pop("sandbox_token", None)
                if (not isinstance(identifier, str) or not UUID.fullmatch(identifier)
                        or not isinstance(token, str) or not TOKEN.fullmatch(token)):
                    raise ValueError(DENIED)
                root = self.workspaces / identifier
                # Bounded number of persistent lock files; serializes same-UUID work and disposal.
                with locked(self.locks / identifier[:3]):
                    engine = self.authenticate(root, token)
                    if name == DISPOSE:
                        if values.get("confirm") is not True:
                            raise ValueError("Set confirm=true only after authorizing permanent deletion.")
                        response = self.dispose(root, engine, request)
                    else:
                        if name == "rpa_sandbox_start":
                            values.update(engine=engine, mode="cpu")
                        if name == "rpa_record_start":
                            values["browser"] = False
                        forwarded = {**request, "params": {**params, "arguments": values}}
                        response = self.client(root, engine).call(forwarded)
        except ValueError as exc:
            response = tool_result({"error": str(exc)}, failed=True)
        except (OSError, RuntimeError):
            response = tool_result({"error": "Isolated sandbox operation failed. Check the server locally."}, failed=True)
        if params.get("_meta", {}).get(api.PROTOCOL_KEY) == api.MODERN_PROTOCOL and "result" in response:
            response["result"].update(resultType="complete", _meta={
                api.SERVER_INFO_KEY: {**api.SERVER_INFO, "name": "rpa-sandbox-isolated", "version": self.version}})
        return response

    def identity(self, identifier):
        if not UUID.fullmatch(identifier):
            raise ValueError("Use the sandbox's full UUID.")
        root = self.workspaces / identifier
        info = root.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError("This sandbox directory is not private or valid.")
        data = read_private_json(root / "identity.json")
        if (not isinstance(data, dict) or set(data) != {"sandbox_id", "agent_name"}
                or data["sandbox_id"] != identifier or not isinstance(data["agent_name"], str)):
            raise ValueError("This sandbox has invalid identity metadata.")
        return data

    def operator_list(self):
        found = []
        for path in self.workspaces.iterdir():
            if UUID.fullmatch(path.name):
                try:
                    found.append(self.identity(path.name))
                except (OSError, ValueError):
                    continue
        return {"sandboxes": sorted(found, key=lambda entry: (entry["agent_name"].casefold(), entry["sandbox_id"]))}

    def operator_show(self, identifier, include_token=False):
        if not UUID.fullmatch(identifier):
            raise ValueError("Use the sandbox's full UUID.")
        with locked(self.locks / identifier[:3]):
            try:
                data = self.identity(identifier)
            except FileNotFoundError:
                raise ValueError("Sandbox not found.") from None
            if include_token:
                try:
                    token = read_private_json(self.vault / (identifier + ".json"))["sandbox_token"]
                    if not isinstance(token, str) or not TOKEN.fullmatch(token):
                        raise ValueError(DENIED)
                    self.authenticate(self.workspaces / identifier, token)
                except (OSError, ValueError, KeyError, TypeError):
                    raise ValueError("No recoverable token is stored for this sandbox.") from None
                data["sandbox_token"] = token
            return data

    def close(self):
        for worker in self.clients.values():
            worker.close()


def bridge(version):
    os.umask(0o077)
    service = Isolated(os.environ, version)
    try:
        while line := sys.stdin.buffer.readline(MAX_LINE + 1):
            identifier = None
            if len(line) > MAX_LINE:
                break
            try:
                request = json.loads(line)
                identifier = request.get("id") if isinstance(request, dict) else None
            except (ValueError, UnicodeError):
                response = api.error(-32700, "Parse error")
            else:
                response = service.dispatch(request)
            if response is not None:
                print(json.dumps({"jsonrpc": "2.0", "id": identifier, **response}, ensure_ascii=True), flush=True)
    finally:
        service.close()
    return 0


def operator_main():
    parser = argparse.ArgumentParser(description="Local owner-only isolated sandbox administration.")
    parser.add_argument("--root", required=True)
    parser.add_argument("--engine", choices=("docker", "podman"))
    parser.add_argument("--limit", type=int)
    verbs = parser.add_subparsers(dest="verb", required=True)
    verbs.add_parser("list")
    create = verbs.add_parser("create")
    create.add_argument("name")
    create.add_argument("--include-token", action="store_true")
    show = verbs.add_parser("show")
    show.add_argument("uuid")
    show.add_argument("--include-token", action="store_true")
    args = parser.parse_args()
    env = dict(os.environ, RPA_ISOLATED_ROOT=args.root)
    if args.engine:
        env["RPA_ISOLATED_ENGINE"] = args.engine
    if args.limit is not None:
        env["RPA_ISOLATED_LIMIT"] = str(args.limit)
    os.umask(0o077)
    try:
        service = Isolated(env, api.VERSION)
        if args.verb == "create":
            data = json.loads(service.create(args.name)["result"]["content"][0]["text"])
            if not args.include_token:
                data.pop("sandbox_token")
        elif args.verb == "show":
            data = service.operator_show(args.uuid, args.include_token)
        else:
            data = service.operator_list()
        print(json.dumps(data, ensure_ascii=True))
    except (OSError, ValueError) as exc:
        parser.exit(1, f"RPA Sandbox: {exc}\n")


if __name__ == "__main__":
    operator_main()
