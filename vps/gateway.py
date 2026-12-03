"""Authenticated loopback MCP Streamable HTTP gateway for fixed and isolated profiles."""

import argparse
from collections import Counter
from dataclasses import dataclass
import hashlib
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import select
import signal
import stat
import subprocess
import sys
import tempfile
import threading
import time
from urllib.parse import urlsplit

PROTOCOLS = {"2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25"}
SLUG = re.compile(r"[a-z][a-z0-9-]{0,31}")
ROUTE = re.compile(r"/mcp/([a-z][a-z0-9-]{0,31})")
BEARER = re.compile(r"Bearer ([A-Za-z0-9_-]{32,128})", re.IGNORECASE)
SESSION_ID = re.compile(r"[A-Za-z0-9_-]{43}")
SANDBOX_ID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}")
SANDBOX_TOKEN = re.compile(r"[A-Za-z0-9_-]{43}")
ISOLATED_SERVER_NAME = "rpa-sandbox-isolated"
FILES_TOOL = "rpa_sandbox_files"
GUEST_DEV_TOOL = "rpa_sandbox_dev_run"
VNC_HOST = re.compile(r"[A-Za-z0-9:][A-Za-z0-9.:-]{0,252}")
DISCOVERY_TOOLS = {
    "rpa_workflow_guide", "rpa_list_workflows", "rpa_inspect_workflow",
    "rpa_list_collections", "rpa_list_pipelines", "rpa_list_runs", "rpa_list_failures",
}
INPUT_TOOLS = {"rpa_replay_workflow", "rpa_run_pipeline"}
VNC_TOOLS = INPUT_TOOLS | {"rpa_read_screen"}
ISOLATED_LIFECYCLE = {"rpa_sandbox_status", "rpa_sandbox_start", "rpa_sandbox_stop", "rpa_sandbox_remove"}
METHODS = {
    "ping", "tools/list", "tools/call", "resources/list", "resources/read",
    "resources/templates/list", "prompts/list", "prompts/get",
}
NOTIFICATIONS = {"notifications/initialized", "notifications/cancelled"}
MAX_HTTP = 32
MAX_SESSIONS = 24
MAX_PER_PROFILE = 4
MAX_REQUEST = 1024 * 1024
MAX_RESPONSE = 16 * 1024 * 1024
SESSION_IDLE = 600
BODY_TIMEOUT = 10
CALL_TIMEOUT = 150
MAX_CALLS_PER_SESSION = 128
SECRET_ENV = {"RPA_VNC_HOST", "RPA_VNC_PORT", "VNC_PASSWORD", "RPA_OCR_DEVICE", "RPA_REPLAY_TIMEOUT"}


def only_private_json(path):
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), "r", encoding="utf-8") as stream:
        metadata = os.fstat(stream.fileno())
        if not stat.S_ISREG(metadata.st_mode) or metadata.st_uid != os.getuid() or metadata.st_mode & 0o077:
            raise ValueError("Configuration files must be owner-only regular files.")
        raw = stream.read(MAX_REQUEST + 1)
        if len(raw) > MAX_REQUEST:
            raise ValueError("Configuration file is too large.")
        return decode(raw)


def unique(pairs):
    output = {}
    for key, value in pairs:
        if key in output:
            raise ValueError("Duplicate JSON property.")
        output[key] = value
    return output


def decode(raw):
    def reject_constant(value):
        raise ValueError(f"Invalid JSON constant {value}.")
    return json.loads(raw, parse_constant=reject_constant, object_pairs_hook=unique)


def json_bytes(data):
    return json.dumps(data, ensure_ascii=True, allow_nan=False, separators=(",", ":")).encode()


def absolute(value, kind):
    if not isinstance(value, str) or not Path(value).is_absolute():
        raise ValueError(f"{kind} must be an absolute path.")
    raw = Path(value)
    target = raw.resolve(strict=True)
    if kind in {"workspace", "recordings"} and not target.is_dir():
        raise ValueError(f"{kind} must be a directory.")
    if kind in {"python", "server"} and not target.is_file():
        raise ValueError(f"{kind} must be a file.")
    if kind == "python" and not os.access(raw, os.X_OK):
        raise ValueError("python must point to an executable.")
    if kind == "server" and raw.name != "server.py":
        raise ValueError("server must point to the trusted MCP bundle's server.py.")
    # Python uses its invocation path to locate a virtual environment.
    return str(raw if kind == "python" else target)


def origin(value):
    if not isinstance(value, str) or not value.startswith("https://") or not value.isascii():
        raise ValueError("Use exact, canonical HTTPS origins.")
    parsed = urlsplit(value)
    if (not parsed.hostname or parsed.username is not None or parsed.password is not None
            or parsed.path or parsed.query or parsed.fragment
            or value != f"https://{parsed.netloc}" or parsed.netloc != parsed.netloc.lower()
            or any(character in value for character in (" ", "\t", "\r", "\n", "\\"))
            or (parsed.port is not None and not 1 <= parsed.port <= 65535)):
        raise ValueError("Use exact, canonical HTTPS origins, without any path or credentials.")
    return value


@dataclass(frozen=True)
class Profile:
    python: str
    server: str
    workspace: str
    recordings: str
    env: dict
    allow_replay: bool
    isolated_root: str | None = None
    allow_files: bool = False
    allow_guest_dev: bool = False

    @classmethod
    def isolated(cls, python, server, root, *, engine="docker", limit=8, allow_replay=False, graphics="cpu", allow_files=False, allow_guest_dev=False):
        raw = Path(root)
        directory = Path(absolute(str(raw), "workspace"))
        metadata = directory.stat()
        if raw.is_symlink() or metadata.st_uid != os.getuid() or (metadata.st_mode & 0o077):
            raise ValueError("isolated_root must be an owner-only, non-symlink directory.")
        if engine not in ("docker", "podman") or type(limit) is not int or not 1 <= limit <= 128:
            raise ValueError("Choose docker or podman and an isolated_limit between 1 and 128.")
        if any(type(flag) is not bool for flag in (allow_replay, allow_files, allow_guest_dev)):
            raise ValueError("allow_replay, allow_files, and allow_guest_dev must be booleans.")
        if graphics not in ("auto", "cpu", "mesa", "nvidia"):
            raise ValueError("isolated_graphics must be auto, cpu, mesa, or nvidia.")
        env = {"RPA_ISOLATED_ROOT": str(directory), "RPA_ISOLATED_ENGINE": engine,
               "RPA_ISOLATED_GRAPHICS": graphics,
               "RPA_ISOLATED_LIMIT": str(limit), "RPA_REPLAY_TIMEOUT": "120"}
        if allow_guest_dev:
            env["RPA_ISOLATED_GUEST_DEV"] = "1"
        return cls(str(python), str(server), str(directory), "", env, allow_replay, str(directory),
                   allow_files, allow_guest_dev)

    @property
    def tools(self):
        return (DISCOVERY_TOOLS | (VNC_TOOLS if self.allow_replay else set())
                | (ISOLATED_LIFECYCLE if self.isolated_root else set())
                | ({FILES_TOOL} if self.isolated_root and self.allow_files else set())
                | ({GUEST_DEV_TOOL} if self.isolated_root and self.allow_guest_dev else set()))

    def accepts(self, name, arguments):
        if not isinstance(name, str) or name not in self.tools or not isinstance(arguments, dict):
            return False
        if "workspace_id" in arguments:
            return False
        credentials = {"sandbox_id", "sandbox_token"}
        if not self.isolated_root or name == "rpa_workflow_guide":
            return not credentials.intersection(arguments)
        if name == "rpa_sandbox_start" and arguments.get("action") == "allocate":
            if not {"action", "agent_name"} <= arguments.keys() <= {"action", "agent_name", "sandbox_name"}:
                return False
            return all(isinstance(arguments[key], str) and 1 <= len(arguments[key]) <= 80
                       for key in arguments.keys() - {"action"})
        if name == "rpa_sandbox_start" and (
                arguments.keys() - credentials - {"mode", "action", "device_id"}
                or arguments.get("action", "start") != "start"
                or arguments.get("mode", "cpu") not in ("cpu", "mesa", "nvidia")
                or ("device_id" in arguments and (arguments.get("mode") not in ("mesa", "nvidia")
                    or not isinstance(arguments["device_id"], str) or not 1 <= len(arguments["device_id"]) <= 48))):
            return False
        if name == GUEST_DEV_TOOL and (
                arguments.keys() != credentials | {"action"} or arguments.get("action") != "run_java_source"):
            return False
        if name == "rpa_sandbox_stop" and arguments.keys() != credentials:
            return False
        if name == "rpa_sandbox_remove" and (
                arguments.keys() != credentials | {"confirm"} or arguments.get("confirm") is not True):
            return False
        identifier, token = (arguments.get(key) for key in ("sandbox_id", "sandbox_token"))
        return (isinstance(identifier, str) and SANDBOX_ID.fullmatch(identifier) is not None
                and isinstance(token, str) and SANDBOX_TOKEN.fullmatch(token) is not None)


    @property
    def input_key(self):
        return self.env["RPA_VNC_HOST"].casefold().rstrip("."), int(self.env["RPA_VNC_PORT"])


def load_config(path):
    config = only_private_json(path)
    required = {"port", "allowed_origins", "python", "bundle", "tokens", "environments"}
    if not isinstance(config, dict) or set(config) != required:
        raise ValueError("Provide port, allowed_origins, python, bundle, tokens, and environments.")
    port = config["port"]
    if type(port) is not int or not 1024 <= port <= 65535:
        raise ValueError("port must be an integer between 1024 and 65535.")
    if not isinstance(config["allowed_origins"], list):
        raise ValueError("allowed_origins must be a list.")
    allowed = frozenset(origin(item) for item in config["allowed_origins"])
    python = absolute(config["python"], "python")
    bundle = config["bundle"]
    if not isinstance(bundle, str) or not Path(bundle).is_absolute():
        raise ValueError("bundle must be an absolute directory path.")
    server = absolute(str(Path(bundle, "server", "server.py")), "server")
    if not isinstance(config["environments"], dict) or not 1 <= len(config["environments"]) <= 64:
        raise ValueError("Configure between 1 and 64 environments.")
    profiles, roots = {}, []
    required = {"workspace", "recordings"}
    optional = {"env_file", "allow_replay"}
    for name, value in config["environments"].items():
        if not SLUG.fullmatch(name) or not isinstance(value, dict):
            raise ValueError("Invalid environment name or configuration fields.")
        if "isolated_root" in value:
            if set(value) - {"isolated_root", "isolated_engine", "isolated_limit", "isolated_graphics", "allow_replay", "allow_files", "allow_guest_dev"}:
                raise ValueError("An isolated profile must not include fixed workspace, recordings, or VNC settings.")
            root = value["isolated_root"]
            if not isinstance(root, str):
                raise ValueError("isolated_root must be an absolute path.")
            profile = Profile.isolated(python, server, root, engine=value.get("isolated_engine", "docker"),
                                       limit=value.get("isolated_limit", 8), graphics=value.get("isolated_graphics", "cpu"),
                                       allow_replay=value.get("allow_replay", False),
                                       allow_files=value.get("allow_files", False),
                                       allow_guest_dev=value.get("allow_guest_dev", False))
            locations = [Path(profile.isolated_root)]
        else:
            if not required <= set(value) <= required | optional:
                raise ValueError("Invalid environment name or configuration fields.")
            workspace, recordings = [absolute(value[key], key) for key in ("workspace", "recordings")]
            locations = [Path(workspace), Path(recordings)]
        if any(a == b or a.is_relative_to(b) or b.is_relative_to(a) for a in locations for b in roots):
            raise ValueError("Different environments must not share or contain each other's data directories.")
        roots.extend(locations)
        if "isolated_root" in value:
            profiles[name] = profile
            continue
        env = {"RPA_REPLAY_TIMEOUT": "120"}
        extra = {}
        if "env_file" in value:
            env_path = value["env_file"]
            if not isinstance(env_path, str) or not Path(env_path).is_absolute():
                raise ValueError("env_file must be an absolute path.")
            extra = only_private_json(env_path)
            if (not isinstance(extra, dict) or set(extra) - SECRET_ENV
                    or any(not isinstance(item, str) or "\0" in item or len(item) > 2048 for item in extra.values())):
                raise ValueError("Invalid environment settings file.")
            env.update(extra)
        allow_replay = value.get("allow_replay", False)
        if type(allow_replay) is not bool:
            raise ValueError("allow_replay must be a boolean.")
        vnc_keys = {"RPA_VNC_HOST", "RPA_VNC_PORT"}
        if allow_replay and not vnc_keys <= extra.keys():
            raise ValueError("Fixed replay requires an explicit VNC host and port in a private env_file.")
        if ((vnc_keys.intersection(env) and
             (not vnc_keys <= env.keys() or not VNC_HOST.fullmatch(env["RPA_VNC_HOST"])
              or not re.fullmatch(r"[0-9]{1,5}", env["RPA_VNC_PORT"])
              or not 1 <= int(env["RPA_VNC_PORT"]) <= 65535))
                or not re.fullmatch(r"[0-9]{1,3}", env["RPA_REPLAY_TIMEOUT"])
                or not 1 <= int(env["RPA_REPLAY_TIMEOUT"]) <= 120):
            raise ValueError("Invalid fixed VNC endpoint or replay timeout.")
        profiles[name] = Profile(python, server, workspace, recordings, env, allow_replay)
    tokens = config["tokens"]
    if not isinstance(tokens, dict) or not 1 <= len(tokens) <= 128:
        raise ValueError("Configure between 1 and 128 labeled tokens.")
    grants = {}
    for label, value in tokens.items():
        if not SLUG.fullmatch(label) or not isinstance(value, dict) or set(value) != {"sha256", "environments"}:
            raise ValueError("Invalid token label or configuration fields.")
        digest, names = value["sha256"], value["environments"]
        if (not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest) or digest in grants
                or not isinstance(names, list) or not names
                or any(not isinstance(name, str) or name not in profiles for name in names)):
            raise ValueError("Each token needs a distinct SHA-256 digest and a list of permitted environments.")
        grants[digest] = frozenset(names)
    return port, allowed, profiles, grants


class Upstream:
    def __init__(self, profile, temporary_directory):
        env = {
            "PATH": os.defpath, "HOME": profile.workspace, "TMPDIR": temporary_directory,
            "LANG": "C.UTF-8", "PYTHONUNBUFFERED": "1", "PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK": "True",
            "OMP_NUM_THREADS": "1", **profile.env,
        }
        if not profile.isolated_root:
            env.update(RPA_WORKSPACE=profile.workspace, RPA_RECORDINGS_DIR=profile.recordings)
        else:
            # Use the operator's local engine context for Docker Desktop/rootless Podman.
            # Never inherit the gateway's VNC or workflow credentials from the host.
            env["HOME"] = str(Path.home())
            for key in ("DOCKER_HOST", "CONTAINER_HOST", "XDG_RUNTIME_DIR"):
                if key in os.environ:
                    env[key] = os.environ[key]
        self.process = subprocess.Popen(
            [profile.python, profile.server], cwd=profile.workspace, env=env,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            start_new_session=True, bufsize=0,
        )
        self.stdin = self.process.stdin.fileno()
        self.stdout = self.process.stdout.fileno()
        os.set_blocking(self.stdin, False)
        os.set_blocking(self.stdout, False)
        self.buffer = bytearray()
        self.lock = threading.Lock()
        self.last_used = time.monotonic()
        self.protocol = None
        self.calls = 0

    @staticmethod
    def remaining(deadline):
        duration = deadline - time.monotonic()
        if duration <= 0:
            raise TimeoutError("Upstream request deadline exceeded.")
        return duration

    def exchange(self, request):
        deadline = time.monotonic() + CALL_TIMEOUT
        data = memoryview(json_bytes(request) + b"\n")
        while data:
            _, ready, _ = select.select([], [self.stdin], [], self.remaining(deadline))
            if not ready:
                raise TimeoutError("Upstream was not writable.")
            data = data[os.write(self.stdin, data):]
        if "id" not in request:
            return None
        while True:
            end = self.buffer.find(b"\n")
            if end >= 0:
                line = self.buffer[:end]
                del self.buffer[:end + 1]
                if len(line) > MAX_RESPONSE:
                    raise ValueError("Upstream response too large.")
                result = decode(line)
                if (not isinstance(result, dict) or result.get("jsonrpc") != "2.0"
                        or result.get("id") != request["id"] or type(result.get("id")) is not type(request["id"])):
                    raise ValueError("Unexpected upstream response.")
                return result
            if len(self.buffer) > MAX_RESPONSE:
                raise ValueError("Upstream response too large.")
            ready, _, _ = select.select([self.stdout], [], [], self.remaining(deadline))
            if not ready:
                raise TimeoutError("Upstream did not respond.")
            data = os.read(self.stdout, 65536)
            if not data:
                raise EOFError("Upstream disconnected.")
            self.buffer.extend(data)

    def abort(self):
        if self.process.poll() is None:
            try:
                os.killpg(self.process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass

    def close(self):
        try:
            self.process.stdin.close()
            try:
                self.process.wait(timeout=1)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(self.process.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
                try:
                    self.process.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    self.abort()
                    self.process.wait()
        finally:
            self.process.stdout.close()


class Gateway(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 16

    def __init__(self, port, allowed, profiles, grants, *, temporary_parent=None):
        # Never let a config option or a proxy header change the listen address.
        super().__init__(("127.0.0.1", port), Handler)
        self.origins, self.profiles, self.grants = allowed, profiles, grants
        self.hosts = {urlsplit(value).netloc for value in allowed}
        for host in ("127.0.0.1", "localhost"):
            self.hosts |= {host, f"{host}:{self.server_port}"}
        self.slots = threading.BoundedSemaphore(MAX_HTTP)
        self.sessions = {}
        self.guard = threading.Lock()
        self.input_locks = {profile.input_key: threading.Lock() for profile in profiles.values()
                            if profile.allow_replay and not profile.isolated_root}
        self.interrupted = set()
        self.stop_janitor = threading.Event()
        self.temp = tempfile.TemporaryDirectory(prefix="rpa-vps-", dir=temporary_parent or ("/tmp" if sys.platform == "darwin" else None))
        self.temp_dirs = {}
        for index, name in enumerate(profiles):
            directory = Path(self.temp.name, str(index))
            directory.mkdir(mode=0o700)
            self.temp_dirs[name] = str(directory)
        self.janitor = threading.Thread(target=self.expire, daemon=True)
        self.janitor.start()

    def process_request(self, request, address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, address)
        except BaseException:
            self.slots.release()
            raise

    def process_request_thread(self, request, address):
        try:
            super().process_request_thread(request, address)
        finally:
            self.slots.release()

    def handle_error(self, request, client_address):
        # Do not log request, path, headers, process output, or environment contents.
        pass

    def start_session(self, name, digest):
        with self.guard:
            counts = Counter(key for key, _, _ in self.sessions.values())
            if len(self.sessions) >= MAX_SESSIONS or counts[name] >= MAX_PER_PROFILE:
                return None, None
            identifier = secrets.token_urlsafe(32)
            upstream = Upstream(self.profiles[name], self.temp_dirs[name])
            upstream.lock.acquire()
            self.sessions[identifier] = (name, digest, upstream)
            return identifier, upstream

    def find(self, identifier, name, digest):
        with self.guard:
            match = self.sessions.get(identifier)
            return match[2] if match and match[0] == name and hmac.compare_digest(match[1], digest) else None

    def discard(self, identifier, upstream):
        with self.guard:
            match = self.sessions.get(identifier)
            if not match or match[2] is not upstream:
                return
            del self.sessions[identifier]
        upstream.close()

    def expire(self):
        while not self.stop_janitor.wait(15):
            with self.guard:
                entries = list(self.sessions.items())
            for identifier, (_, _, upstream) in entries:
                if not upstream.lock.acquire(blocking=False):
                    continue
                try:
                    if time.monotonic() - upstream.last_used > SESSION_IDLE:
                        self.discard(identifier, upstream)
                finally:
                    upstream.lock.release()

    def server_close(self):
        self.stop_janitor.set()
        self.janitor.join()
        super().server_close()
        with self.guard:
            entries = list(self.sessions.items())
        for identifier, (_, _, upstream) in entries:
            if upstream.lock.acquire(blocking=False):
                try:
                    self.discard(identifier, upstream)
                finally:
                    upstream.lock.release()
            else:
                upstream.abort()
        self.temp.cleanup()


def public_tools(response, allowed):
    result = response.get("result")
    if isinstance(result, dict) and isinstance(result.get("tools"), list):
        result["tools"] = [tool for tool in result["tools"]
                           if isinstance(tool, dict) and tool.get("name") in allowed]
        for tool in result["tools"]:
            tool.get("inputSchema", {}).get("properties", {}).pop("workspace_id", None)
    return response


class Handler(BaseHTTPRequestHandler):
    server_version = "RPA-Sandbox-MCP"
    sys_version = ""

    def setup(self):
        self.request.settimeout(BODY_TIMEOUT)
        super().setup()

    def log_message(self, *args):
        pass

    def reply(self, code, data=None, **headers):
        body = b"" if data is None else json_bytes(data)
        self.send_response(code)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if data is not None:
            self.send_header("Content-Type", "application/json")
        for key, value in headers.items():
            self.send_header(key.replace("_", "-"), value)
        self.end_headers()
        if body:
            self.wfile.write(body)

    def denied(self, code, message, **headers):
        self.reply(code, {"error": message}, **headers)

    def route(self):
        values = self.headers.get_all("Origin", [])
        hosts = self.headers.get_all("Host", [])
        if (len(values) > 1 or (values and values[0] not in self.server.origins)
                or len(hosts) != 1 or hosts[0].lower() not in self.server.hosts):
            self.denied(403, "Origin or host is not permitted.")
            return None
        authorization = self.headers.get_all("Authorization", [])
        match = BEARER.fullmatch(authorization[0]) if len(authorization) == 1 else None
        endpoint = ROUTE.fullmatch(self.path)
        name = endpoint[1] if endpoint else None
        digest = hashlib.sha256(match[1].encode()).hexdigest() if match else ""
        permitted = self.server.grants.get(digest, ())
        # Do not expose which environment names exist to unauthenticated clients.
        if name not in permitted:
            self.denied(401, "A valid profile bearer token is required.",
                        WWW_Authenticate='Bearer realm="RPA Sandbox MCP"')
            return None
        return name, digest

    def current(self, name, digest):
        ids = self.headers.get_all("MCP-Session-Id", [])
        if len(ids) != 1 or not SESSION_ID.fullmatch(ids[0]):
            self.denied(400, "A valid MCP-Session-Id is required.")
            return None, None
        upstream = self.server.find(ids[0], name, digest)
        if not upstream:
            self.denied(404, "MCP session is not available.")
            return None, None
        versions = self.headers.get_all("MCP-Protocol-Version", [])
        if len(versions) > 1 or (versions and versions[0] != upstream.protocol):
            self.denied(400, "MCP-Protocol-Version does not match the negotiated session.")
            return None, None
        return ids[0], upstream

    def do_GET(self):
        if self.route():
            self.denied(405, "GET/SSE is not supported.", Allow="POST, DELETE")

    def do_DELETE(self):
        route = self.route()
        if route is None:
            return
        name, digest = route
        identifier, upstream = self.current(name, digest)
        if upstream is None:
            return
        if not upstream.lock.acquire(blocking=False):
            self.denied(409, "MCP session is busy.")
            return
        try:
            if self.server.find(identifier, name, digest) is not upstream:
                self.denied(404, "MCP session is not available.")
                return
            self.server.discard(identifier, upstream)
            self.reply(204)
        finally:
            upstream.lock.release()

    def body(self):
        if self.headers.get("Transfer-Encoding") is not None:
            self.denied(400, "Transfer-Encoding is not supported.")
            return None
        if self.headers.get_content_type() != "application/json":
            self.denied(415, "Use application/json.")
            return None
        accept = self.headers.get("Accept", "*/*")
        if not any(item.split(";", 1)[0].strip() in {"application/json", "application/*", "*/*"}
                   for item in accept.split(",")):
            self.denied(406, "This endpoint returns application/json.")
            return None
        lengths = self.headers.get_all("Content-Length", [])
        if len(lengths) != 1 or not re.fullmatch(r"[0-9]{1,8}", lengths[0]):
            self.denied(411, "A valid Content-Length is required.")
            return None
        length = int(lengths[0])
        if not 0 < length <= MAX_REQUEST:
            self.denied(413, "Request body too large or empty.")
            return None
        try:
            deadline = time.monotonic() + BODY_TIMEOUT
            raw = bytearray()
            while len(raw) < length:
                self.request.settimeout(Upstream.remaining(deadline))
                chunk = self.rfile.read1(min(65536, length - len(raw)))
                if not chunk:
                    raise ValueError("Incomplete body.")
                raw.extend(chunk)
            body = decode(raw)
        except (ValueError, UnicodeError, TimeoutError, RecursionError):
            self.denied(400, "Invalid JSON body.")
            return None
        finally:
            self.request.settimeout(BODY_TIMEOUT)
        if (not isinstance(body, dict) or body.get("jsonrpc") != "2.0"
                or not isinstance(body.get("method"), str)
                or ("id" in body and type(body["id"]) not in (int, str))
                or not isinstance(body.get("params", {}), dict)):
            self.denied(400, "Send one JSON-RPC 2.0 message; batches are not supported.")
            return None
        return body

    def initialize(self, name, digest, message):
        versions = self.headers.get_all("MCP-Protocol-Version", [])
        offered = message.get("params", {}).get("protocolVersion")
        if ("id" not in message or self.headers.get_all("MCP-Session-Id") or not isinstance(offered, str)
                or len(versions) > 1 or (versions and versions[0] not in PROTOCOLS)):
            self.denied(400, "Invalid initialize request.")
            return
        try:
            identifier, upstream = self.server.start_session(name, digest)
        except OSError:
            self.denied(502, "Could not start the profile MCP server.")
            return
        if upstream is None:
            self.denied(429, "MCP session limit reached.", Retry_After="30")
            return
        try:
            result = upstream.exchange(message)
            handshake = result.get("result", {})
            protocol = handshake.get("protocolVersion")
            if protocol not in PROTOCOLS:
                raise ValueError("Unsupported upstream protocol.")
            if (self.server.profiles[name].isolated_root
                    and handshake.get("serverInfo", {}).get("name") != ISOLATED_SERVER_NAME):
                raise ValueError("MCP bundle does not support isolated mode.")
            upstream.protocol = protocol
            upstream.last_used = time.monotonic()
            self.reply(200, result, MCP_Session_Id=identifier, MCP_Protocol_Version=protocol)
        except (ValueError, EOFError, OSError, TypeError, AttributeError, RecursionError) as exc:
            self.server.discard(identifier, upstream)
            self.denied(504 if isinstance(exc, TimeoutError) else 502, "Profile MCP initialization failed.")
        finally:
            upstream.lock.release()

    def do_POST(self):
        route = self.route()
        if route is None:
            return
        name, digest = route
        message = self.body()
        if message is None:
            return
        method = message["method"]
        if method == "initialize":
            self.initialize(name, digest, message)
            return
        identifier, upstream = self.current(name, digest)
        if upstream is None:
            return
        if "id" not in message:
            if method not in NOTIFICATIONS:
                self.denied(400, "Notification not supported.")
                return
        elif method not in METHODS:
            self.reply(200, {"jsonrpc": "2.0", "id": message["id"],
                             "error": {"code": -32601, "message": "Method not available."}})
            return
        profile = self.server.profiles[name]
        tool = None
        if method == "tools/call":
            params = message.get("params", {})
            arguments = params.get("arguments", {})
            tool = params.get("name")
            if not profile.accepts(tool, arguments):
                self.reply(200, {"jsonrpc": "2.0", "id": message["id"], "result": {
                    "isError": True, "content": [{"type": "text", "text": "Tool or arguments not available on this profile."}],
                }})
                return
        if not upstream.lock.acquire(blocking=False):
            self.denied(409, "MCP session is busy.")
            return
        input_lock = None
        input_started = False
        try:
            if self.server.find(identifier, name, digest) is not upstream:
                self.denied(404, "MCP session is not available.")
                return
            if upstream.calls >= MAX_CALLS_PER_SESSION:
                self.server.discard(identifier, upstream)
                self.denied(404, "MCP session reached its request limit; create a new session.")
                return
            # Isolated MCP serializes operations per authorized sandbox UUID, not per gateway session.
            if tool in INPUT_TOOLS and not profile.isolated_root:
                lock = self.server.input_locks[profile.input_key]
                if not lock.acquire(blocking=False):
                    self.denied(409, "The configured desktop is busy.")
                    return
                input_lock = lock
                if profile.input_key in self.server.interrupted:
                    self.denied(409, "Previous input did not complete; an operator must check the desktop.")
                    return
                input_started = True
            upstream.calls += 1
            result = upstream.exchange(message)
            input_started = False
            upstream.last_used = time.monotonic()
            if result is None:
                self.reply(202)
            else:
                if method == "tools/list":
                    result = public_tools(result, profile.tools)
                self.reply(200, result)
        except (EOFError, OSError, ValueError, TypeError, AttributeError, RecursionError) as exc:
            if input_started:
                self.server.interrupted.add(profile.input_key)
            self.server.discard(identifier, upstream)
            detail = ("Input status is unknown; ask an operator to inspect the desktop."
                      if input_started or (profile.isolated_root and tool in INPUT_TOOLS)
                      else "Profile MCP request did not complete; create a new session.")
            self.denied(504 if isinstance(exc, TimeoutError) else 502, detail)
        finally:
            if input_lock:
                input_lock.release()
            upstream.lock.release()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path)
    args = parser.parse_args()
    try:
        port, allowed, profiles, grants = load_config(args.config)
        with Gateway(port, allowed, profiles, grants) as server:
            # systemd sends SIGTERM. Trigger graceful server shutdown off its loop.
            def shutdown(_signum, _frame):
                threading.Thread(target=server.shutdown, daemon=True).start()
            signal.signal(signal.SIGTERM, shutdown)
            signal.signal(signal.SIGINT, shutdown)
            print(f"RPA Sandbox MCP Gateway listening on 127.0.0.1:{port}", flush=True)
            server.serve_forever()
    except (OSError, ValueError) as error:
        parser.exit(1, f"Gateway startup failed: {error}\n")


if __name__ == "__main__":
    main()
