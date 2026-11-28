"""Private local worker for the stdio MCP adapters."""

from contextlib import contextmanager
from hashlib import sha256
import json
import os
from multiprocessing import AuthenticationError
from multiprocessing.connection import Connection, answer_challenge, deliver_challenge
from pathlib import Path
import socket
import socketserver
import stat
import subprocess
import sys
import tempfile
import threading
import time

IDLE_SECONDS = 60
START_SECONDS = 90
MAX_LINE = 16 * 1024 * 1024
NATIVE_ENV = {"ld_library_path", "dyld_library_path", "cuda_visible_devices"}
STARTUP_ENV = NATIVE_ENV | {"path", "home", "userprofile", "systemroot", "windir", "tmp", "temp", "tmpdir"}


def endpoint(scope="worker", workspace=None):
    # Match equivalent installed bundles without depending on their installation paths.
    build = sha256()
    for name in ("shared_worker.py", "server.py", "authoring.py", "collection_store.py",
                 "gui_recorder-v7.py", "apple_vision.py", "apple_vision.swift", "ocr_runtime.py", "pipelines.py", "record.py",
                 "replay_runtime.py", "vnc_profile.py", "sandbox_runtime.py", "python_environment.py", "broker.py", "ocr_service.py"):
        build.update(Path(__file__).with_name(name).read_bytes())
    for name in ("Containerfile", "Containerfile.macos", "compose.yml", "start-desktop.sh"):
        build.update((Path(__file__).parent / "sandbox" / name).read_bytes())
    build.update(scope.encode())
    if scope == "worker":
        build.update(os.fsencode(sys.prefix))
        build.update(os.fsencode(workspace or os.environ.get("RPA_WORKSPACE", "")))
    build.update(json.dumps({name: value for name, value in os.environ.items()
                             if name.lower() in NATIVE_ENV}, sort_keys=True).encode())
    home_key = sha256(os.fsencode(Path.home())).hexdigest()[:10]
    directory = Path(tempfile.gettempdir()) / f"rpa-mcp-{home_key}"
    directory.mkdir(mode=0o700, exist_ok=True)
    info = directory.lstat()
    if not stat.S_ISDIR(info.st_mode) or (
        os.name == "posix" and (info.st_uid != os.getuid() or info.st_mode & 0o077)
    ):
        raise OSError("The RPA MCP worker directory is not private.")
    return directory / (build.hexdigest()[:16] + ".sock")


@contextmanager
def locked(path):
    fd = os.open(path, os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        if os.name == "nt":
            import msvcrt

            deadline = time.monotonic() + START_SECONDS
            while True:
                try:
                    msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                    break
                except OSError:
                    if time.monotonic() >= deadline:
                        raise
                    time.sleep(0.1)
        else:
            import fcntl

            fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def connect(path):
    if os.name == "nt":
        try:
            port, key = json.loads(path.read_text(encoding="ascii"))
            client = socket.create_connection(("127.0.0.1", port))
        except (OSError, ValueError):
            return None
        try:
            with Connection(client.dup().detach()) as channel:
                answer_challenge(channel, bytes.fromhex(key))
                deliver_challenge(channel, bytes.fromhex(key))
            return client
        except (OSError, EOFError, AuthenticationError, ValueError):
            client.close()
            return None
    client = socket.socket(socket.AF_UNIX)
    try:
        client.connect(str(path))
        return client
    except OSError:
        client.close()
        return None


def start_or_connect(path, *, interpreter=None, environment=None, entrypoint=None):
    with locked(path.with_suffix(".start")):
        client = connect(path)
        if client is not None:
            return client
        flags = {}
        if os.name == "nt":
            flags["creationflags"] = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
        else:
            flags["start_new_session"] = True
        # The worker receives request settings from the adapter that owns each session.
        env = {key: value for key, value in os.environ.items()
               if key.lower() in STARTUP_ENV}
        if environment:
            env.update(environment)
        process = subprocess.Popen(
            [interpreter or sys.executable, str(entrypoint or Path(__file__).resolve()), "--worker", str(path)],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            env=env, **flags,
        )
        deadline = time.monotonic() + START_SECONDS
        while time.monotonic() < deadline:
            client = connect(path)
            if client is not None:
                return client
            if process.poll() is not None:
                break
            time.sleep(0.05)
        raise RuntimeError("Could not start the shared RPA MCP worker.")


def bridge(version):
    from broker import broker_bridge
    return broker_bridge(version)


def legacy_bridge(version):
    path = endpoint()
    header = json.dumps({"version": version, "env": dict(os.environ)}, ensure_ascii=True).encode() + b"\n"
    for attempt in range(2):
        client = start_or_connect(path)
        try:
            client.sendall(header)
            # The worker may have been shutting down when connect succeeded.
            if client.recv(1) == b"R":
                break
        except (BrokenPipeError, ConnectionResetError):
            pass
        client.close()
        if attempt == 1:
            raise RuntimeError("The shared RPA MCP worker did not accept the connection.")
    with client:
        def forward():
            try:
                for line in sys.stdin.buffer:
                    client.sendall(line)
            except (BrokenPipeError, OSError):
                pass
            finally:
                try:
                    client.shutdown(socket.SHUT_WR)
                except OSError:
                    pass

        threading.Thread(target=forward, daemon=True).start()
        with client.makefile("rb") as replies:
            for reply in replies:
                sys.stdout.buffer.write(reply)
                sys.stdout.buffer.flush()
    return 0


@contextmanager
def request_environment(env):
    baseline = dict(os.environ)
    try:
        os.environ.clear()
        os.environ.update(env)
        yield
    finally:
        os.environ.clear()
        os.environ.update(baseline)


# CPython on Windows supports socket pairs but does not expose UnixStreamServer.
WorkerTransport = socketserver.TCPServer if os.name == "nt" else socketserver.UnixStreamServer


class Worker(socketserver.ThreadingMixIn, WorkerTransport):
    daemon_threads = True
    timeout = 0.5

    def __init__(self, path, api):
        self.api = api
        self.dispatch_lock = threading.Lock()
        self.activity_lock = threading.Lock()
        self.active = 0
        self.last_idle = time.monotonic()
        self.owner = None
        self.ready = False
        self.authkey = os.urandom(32) if os.name == "nt" else None
        super().__init__(("127.0.0.1", 0) if self.authkey else str(path), Session)
        if self.authkey:
            # The per-user rendezvous file is published only after the listener is ready.
            with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as file:
                json.dump([self.server_address[1], self.authkey.hex()], file)
            os.replace(file.name, path)

    def process_request(self, request, address):
        with self.activity_lock:
            self.active += 1
        super().process_request(request, address)

    def process_request_thread(self, request, address):
        try:
            super().process_request_thread(request, address)
        finally:
            with self.activity_lock:
                self.active -= 1
                self.last_idle = time.monotonic()

    def idle(self):
        with self.activity_lock:
            return self.active == 0 and time.monotonic() - self.last_idle >= IDLE_SECONDS


class Session(socketserver.StreamRequestHandler):
    def handle(self):
        if self.server.authkey:
            try:
                with Connection(self.request.dup().detach()) as channel:
                    deliver_challenge(channel, self.server.authkey)
                    answer_challenge(channel, self.server.authkey)
            except (OSError, EOFError, AuthenticationError):
                return
        self.request.settimeout(10)
        line = self.rfile.readline(MAX_LINE + 1)
        try:
            header = json.loads(line)
            env = header["env"]
            version = header["version"]
            if (not isinstance(env, dict) or not isinstance(version, str) or len(line) > MAX_LINE
                    or any(not key or "=" in key or "\0" in key or not isinstance(value, str) or "\0" in value
                           for key, value in env.items())):
                return
        except (ValueError, TypeError, KeyError):
            return
        self.request.sendall(b"R")
        self.request.settimeout(None)
        api = self.server.api
        authoring = api.Authoring()
        startup_error = None
        with self.server.dispatch_lock, request_environment(env):
            os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")
            os.environ.setdefault("OMP_NUM_THREADS", "1")
            try:
                api.configure_environment()
            except (OSError, ValueError):
                pass
            try:
                if not self.server.ready:
                    api.require_ocr()
                    self.server.ready = True
            except RuntimeError as exc:
                startup_error = str(exc)
            env = dict(os.environ)
        try:
            while line := self.rfile.readline(MAX_LINE + 1):
                if len(line) > MAX_LINE:
                    self.reply(None, api.error(-32600, "Request too large"))
                    return
                try:
                    request = json.loads(line)
                except (ValueError, UnicodeError):
                    self.reply(None, api.error(-32700, "Parse error"))
                    continue
                request_id = request.get("id") if isinstance(request, dict) else None
                if startup_error:
                    if isinstance(request, dict) and "id" in request:
                        self.reply(request_id, api.error(-32000, startup_error))
                    continue
                with self.server.dispatch_lock, request_environment(env):
                    response = self.dispatch(api, request, authoring, version)
                if response is not None:
                    self.reply(request_id, response)
        finally:
            with self.server.dispatch_lock, request_environment(env):
                authoring.close()
                if self.server.owner is authoring:
                    self.server.owner = None

    def dispatch(self, api, request, authoring, version):
        if request.get("method") == "rpa/internal/status":
            from ocr_service import request as ocr_request
            return {"result": {"pid": os.getpid(), "python": sys.executable,
                               "workspace": os.environ.get("RPA_WORKSPACE"),
                               "recording": self.server.owner is not None,
                               "ocr": ocr_request("status")}}
        if self.server.owner is not None and self.server.owner.session is None:
            self.server.owner = None
        previous_authoring, previous_info = api.authoring, api.SERVER_INFO
        api.authoring = authoring
        api.SERVER_INFO = {**previous_info, "version": version}
        api.shared_recording_busy = self.server.owner is not None and self.server.owner is not authoring
        try:
            return api.dispatch(request)
        finally:
            api.authoring, api.SERVER_INFO = previous_authoring, previous_info
            api.shared_recording_busy = False
            if authoring.session is not None:
                self.server.owner = authoring
            elif self.server.owner is authoring:
                self.server.owner = None

    def reply(self, identifier, response):
        data = {"jsonrpc": "2.0", "id": identifier, **response}
        self.wfile.write(json.dumps(data, ensure_ascii=True).encode() + b"\n")


def serve(path):
    import server

    # Ensure that a worker detached from a crashed starter cannot replace a live endpoint.
    with locked(path.with_suffix(".worker")):
        path.unlink(missing_ok=True)
        try:
            with Worker(path, server) as worker:
                while not worker.idle():
                    worker.handle_request()
        finally:
            path.unlink(missing_ok=True)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--worker":
        serve(Path(sys.argv[2]))
