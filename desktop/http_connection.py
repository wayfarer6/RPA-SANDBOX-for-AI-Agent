"""Desktop controls for the same private HTTP transport as the VPS gateway."""
from hashlib import sha256
from http.client import HTTPConnection
import importlib.util
import json
import os
from pathlib import Path
import secrets
import socket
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


def _smoke_report(stage, error):
    """Keep production diagnostics private; CI needs only exception types and frames."""
    if error is None or os.environ.get("RPA_ELECTRON_HTTP_TEST_DIAGNOSTICS") != "1":
        return
    from traceback import extract_tb
    frames = " > ".join(f"{Path(f.filename).name}:{f.lineno} ({f.name})"
                        for f in extract_tb(error.__traceback__))
    print(f"HTTP Windows {stage}: {type(error).__name__}; errno={getattr(error, 'errno', None)};"
          f" winerror={getattr(error, 'winerror', None)}; {frames}", file=sys.stderr, flush=True)


class WindowsDesktopGateway(Gateway):
    allow_reuse_address = False
    allow_reuse_port = False

    def handle_error(self, request, client_address):
        _smoke_report("request", sys.exc_info()[1])

    def start_session(self, name, digest):
        try:
            return super().start_session(name, digest)
        except Exception as error:
            _smoke_report("session startup", error)
            raise

    def server_bind(self):
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


_DESKTOP_FIXED_WORKER = r"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).parent))
import server

# This subprocess has no listening socket and no persisted shared-worker
# credentials. The authenticated gateway remains the only public entry point.
try:
    for line in iter(lambda: sys.stdin.buffer.readline(1024 * 1024 + 128), b""):
        if not line.endswith(b"\n"):
            break
        message = json.loads(line)
        response = server.dispatch(message)
        if response is not None:
            print(json.dumps({"jsonrpc": "2.0", "id": message.get("id"), **response},
                             ensure_ascii=True, allow_nan=False), flush=True)
finally:
    server.authoring.close()
"""


class WindowsUpstream:
    """Bounded Streamable HTTP-to-stdio adapter for Windows anonymous pipes."""

    # The shared HTTP request parser calls this deadline helper before opening
    # an upstream session. Keep the same timeout on Windows anonymous pipes.
    remaining = staticmethod(module.Upstream.remaining)

    def __init__(self, profile, temporary_directory):
        import subprocess
        from queue import Queue
        from threading import Lock
        from time import monotonic

        env = {key: value for key, value in os.environ.items()
               if key.upper() in {"SYSTEMROOT", "WINDIR", "USERPROFILE", "LOCALAPPDATA"}}
        env.update(PATH=str(Path(os.environ["SystemRoot"]) / "System32"), HOME=profile.workspace, TMP=temporary_directory, TEMP=temporary_directory,
                   PYTHONUNBUFFERED="1", PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK="True", OMP_NUM_THREADS="1",
                   RPA_WORKSPACE=temporary_directory, RPA_RECORDINGS_DIR=profile.recordings)
        env.update(profile.env)
        self.process = subprocess.Popen([profile.python, "-I", "-B", "-c", _DESKTOP_FIXED_WORKER, profile.server],
            cwd=temporary_directory, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            self.job = WindowsProcessJob(self.process)
        except BaseException:
            self.process.kill()
            self.process.communicate()
            raise
        self.requests, self.results = Queue(maxsize=1), Queue(maxsize=1)
        self.lock = Lock()
        self.last_used, self.protocol, self.calls = monotonic(), None, 0
        self.worker = Thread(target=self.run, daemon=True)
        self.worker.start()

    def run(self):
        while (request := self.requests.get()) is not None:
            try:
                self.process.stdin.write(module.json_bytes(request) + b"\n")
                self.process.stdin.flush()
                result = None
                if "id" in request:
                    line = self.process.stdout.readline(module.MAX_RESPONSE + 2)
                    if not line:
                        raise EOFError("The desktop worker disconnected.")
                    if not line.endswith(b"\n") or len(line) > module.MAX_RESPONSE + 1:
                        raise ValueError("The desktop worker returned an invalid response size.")
                    result = module.decode(line)
                    if (not isinstance(result, dict) or result.get("jsonrpc") != "2.0"
                            or type(result.get("id")) is not type(request["id"]) or result["id"] != request["id"]):
                        raise ValueError("Unexpected desktop worker response.")
                self.results.put((result, None))
            except Exception as error:
                _smoke_report("worker exchange", error)
                self.results.put((None, error))
                return

    def exchange(self, request):
        from queue import Empty
        self.requests.put_nowait(request)
        try:
            result, error = self.results.get(timeout=module.CALL_TIMEOUT)
        except Empty as exc:
            raise TimeoutError("The desktop worker did not respond.") from exc
        if error is not None:
            raise error
        return result

    def abort(self):
        self.job.close()

    def close(self):
        from queue import Full
        from subprocess import TimeoutExpired
        self.abort()
        try:
            self.requests.put_nowait(None)
        except Full:
            pass
        self.worker.join(timeout=2)
        if not self.worker.is_alive():
            # An already-dead worker can leave a pending write buffered on
            # stdin. Closing it must not suppress the gateway's HTTP response.
            try:
                self.process.stdin.close()
            except OSError as error:
                _smoke_report("worker stdin close", error)
            finally:
                self.process.stdout.close()
        try:
            self.process.wait(timeout=2)
        except TimeoutExpired:
            self.process.kill()
            self.process.wait(timeout=2)


class WindowsProcessJob:
    """Own the worker and its descendants, including a replay in progress."""

    def __init__(self, process):
        import ctypes as c
        from ctypes import wintypes as w
        class Basic(c.Structure):
            _fields_ = [("per_process", c.c_int64), ("per_job", c.c_int64), ("flags", w.DWORD),
                        ("min_ws", c.c_size_t), ("max_ws", c.c_size_t), ("active_limit", w.DWORD),
                        ("affinity", c.c_size_t), ("priority", w.DWORD), ("scheduling", w.DWORD)]
        class IO(c.Structure):
            _fields_ = [(name, c.c_uint64) for name in ("reads", "writes", "others", "read", "written", "other")]
        class Extended(c.Structure):
            _fields_ = [("basic", Basic), ("io", IO), ("process_mem", c.c_size_t), ("job_mem", c.c_size_t),
                        ("peak_process", c.c_size_t), ("peak_job", c.c_size_t)]
        api = c.WinDLL("kernel32", use_last_error=True)
        api.CreateJobObjectW.argtypes, api.CreateJobObjectW.restype = (c.c_void_p, w.LPCWSTR), w.HANDLE
        api.SetInformationJobObject.argtypes = (w.HANDLE, c.c_int, c.c_void_p, w.DWORD)
        api.SetInformationJobObject.restype = w.BOOL
        api.AssignProcessToJobObject.argtypes, api.AssignProcessToJobObject.restype = (w.HANDLE, w.HANDLE), w.BOOL
        api.CloseHandle.argtypes, api.CloseHandle.restype = (w.HANDLE,), w.BOOL
        self.release = api.CloseHandle
        self.guard = __import__("threading").Lock()
        self.handle = api.CreateJobObjectW(None, None)
        if not self.handle:
            raise c.WinError(c.get_last_error())
        options = Extended()
        options.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if (not api.SetInformationJobObject(self.handle, 9, c.byref(options), c.sizeof(options))
                or not api.AssignProcessToJobObject(self.handle, w.HANDLE(int(process._handle)))):
            code = c.get_last_error()
            self.close()
            raise c.WinError(code)

    def close(self):
        with self.guard:
            if self.handle:
                self.release(self.handle)
                self.handle = None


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
        if os.name == "nt":
            if isolated_root is not None:
                raise ValueError("Windows HTTP uses a fixed workspace; private agent provisioning is unavailable.")
            # The desktop loads a private copy of the transport module. The
            # self-hosted POSIX entry point and its upstream are not changed.
            module.Upstream = WindowsUpstream
        elif os.name != "posix":
            raise ValueError("Unsupported desktop platform.")
        if type(port) is not int or not 1024 <= port <= 65535:
            raise ValueError("Enter an HTTP port from 1024 to 65535.")
        self.remote_url = tailscale_origin(remote_url)
        self.replay = replay
        self.private_sandboxes = isolated_root is not None
        self.token = secrets.token_urlsafe(32)
        endpoint = {k: v for k, v in env.items() if k in ("RPA_VNC_HOST", "RPA_VNC_PORT", "VNC_PASSWORD")}
        if isolated_root is None:
            if replay and (not module.VNC_HOST.fullmatch(endpoint.get("RPA_VNC_HOST", ""))
                           or not endpoint.get("RPA_VNC_PORT", "").isdigit()
                           or not 1 <= int(endpoint["RPA_VNC_PORT"]) <= 65535):
                raise ValueError("Select a desktop with a valid VNC address before allowing input.")
            profile = Profile(str(python), str(server), str(workspace), str(recordings), endpoint, replay)
        else:
            profile = Profile.isolated(str(python), str(server), isolated_root,
                                       engine=isolated_engine, graphics=isolated_graphics, allow_replay=replay,
                                       allow_files=os.environ.get("RPA_MCP_ALLOW_FILES") == "1",
                                       allow_guest_dev=os.environ.get("RPA_MCP_ALLOW_GUEST_DEV") == "1")
        digest = sha256(self.token.encode()).hexdigest()
        gateway = WindowsDesktopGateway if os.name == "nt" else Gateway
        self.listener = gateway(port, {self.remote_url} if self.remote_url else set(),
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
