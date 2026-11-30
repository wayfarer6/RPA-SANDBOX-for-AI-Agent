"""One authenticated, model-owning OCR process shared by workspace workers.

Only image bytes and OCR options cross this loopback channel. VNC credentials and
workspace paths stay in the caller. JSON is used instead of executable pickle.
"""
from contextlib import redirect_stdout
from hashlib import sha256
import base64
import hmac
import importlib.util
import json
import os
from pathlib import Path
import socket
import socketserver
import stat
import struct
import subprocess
import sys
import tempfile
import threading
import time

MAX_MESSAGE = 64 * 1024 * 1024
START_SECONDS = 30
IDLE_SECONDS = 600
NATIVE_ENV = ("CUDA_VISIBLE_DEVICES", "LD_LIBRARY_PATH", "DYLD_LIBRARY_PATH", "RPA_OCR_DEVICE")


class SharedOCRError(RuntimeError):
    """The isolated OCR process could not complete an OCR request."""


def enabled():
    return os.environ.get("RPA_SHARED_OCR") == "1" and os.environ.get("RPA_OCR_SERVICE_PROCESS") != "1"


def recorder_path():
    sibling = Path(__file__).with_name("gui_recorder-v7.py")
    return sibling if sibling.exists() else Path(__file__).resolve().parents[2] / "sample-rpa/gui_recorder-v7.py"


def endpoint():
    digest = sha256()
    recorder = recorder_path()
    for item in (Path(__file__), Path(__file__).with_name("ocr_runtime.py"), recorder,
                 recorder.with_name("apple_vision.py"), recorder.with_name("apple_vision.swift")):
        if item.exists():
            digest.update(item.read_bytes())
    digest.update(json.dumps({key: os.environ.get(key) for key in NATIVE_ENV}, sort_keys=True).encode())
    home = sha256(os.fsencode(Path.home())).hexdigest()[:12]
    directory = Path(os.environ.get("RPA_OCR_SERVICE_DIR") or Path(tempfile.gettempdir()) / f"rpa-ocr-{home}")
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    info = directory.lstat()
    if not stat.S_ISDIR(info.st_mode) or (os.name == "posix" and (
            info.st_uid != os.getuid() or info.st_mode & 0o077)):
        raise OSError("The shared OCR service directory must be private to the current user.")
    return directory / (digest.hexdigest()[:20] + ".json")


def _read_exact(channel, count):
    data = bytearray()
    while len(data) < count:
        chunk = channel.recv(count - len(data))
        if not chunk:
            raise EOFError("Shared OCR connection closed")
        data.extend(chunk)
    return bytes(data)


def _receive(channel):
    size = struct.unpack("!I", _read_exact(channel, 4))[0]
    if size > MAX_MESSAGE:
        raise ValueError("Shared OCR message is too large")
    return json.loads(_read_exact(channel, size))


def _send(channel, data):
    payload = json.dumps(data, ensure_ascii=True, allow_nan=False).encode()
    if len(payload) > MAX_MESSAGE:
        raise ValueError("Shared OCR message is too large")
    channel.sendall(struct.pack("!I", len(payload)) + payload)


def _connect(path):
    try:
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or (os.name == "posix" and (
                info.st_uid != os.getuid() or info.st_mode & 0o077)):
            raise OSError("The shared OCR rendezvous file must be private.")
        data = json.loads(path.read_text())
        channel = socket.create_connection(("127.0.0.1", int(data["port"])), timeout=3)
        return channel, data["token"]
    except (OSError, ValueError, KeyError):
        return None


def _start_or_connect(path):
    from shared_worker import locked
    with locked(path.with_suffix(".start")):
        connection = _connect(path)
        if connection:
            return connection
        # Never copy workspace credentials into the long-lived shared OCR process.
        keep = {"PATH", "HOME", "USERPROFILE", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "TMPDIR",
                "LANG", "LC_ALL", "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY", "SSL_CERT_FILE",
                "REQUESTS_CA_BUNDLE", *NATIVE_ENV}
        env = {key: value for key, value in os.environ.items() if key.upper() in keep}
        cache = Path(os.environ.get("RPA_OCR_CACHE_HOME") or Path.home() / ".cache/rpa-sandbox/ocr")
        env.update(RPA_OCR_SERVICE_PROCESS="1", PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK="True",
                   OMP_NUM_THREADS="1", PYTHONFAULTHANDLER="1", PADDLE_PDX_CACHE_HOME=str(cache / "paddlex"),
                   PADDLE_HOME=str(cache / "paddle"), HF_HOME=str(cache / "huggingface"),
                   RPA_VISION_CACHE=str(cache / "vision"))
        flags = {"creationflags": subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
        with path.with_suffix(".log").open("a", encoding="utf-8") as log:
            child = subprocess.Popen([os.environ.get("RPA_OCR_PYTHON") or sys.executable,
                                      str(Path(__file__).resolve()), "--serve", str(path)],
                                     env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=log, **flags)
        deadline = time.monotonic() + START_SECONDS
        while time.monotonic() < deadline:
            connection = _connect(path)
            if connection:
                return connection
            if child.poll() is not None:
                break
            time.sleep(.05)
        raise RuntimeError(f"Could not start the shared OCR process. See {path.with_suffix('.log')}")


def request(method, **arguments):
    try:
        path = endpoint()
        channel, token = _start_or_connect(path)
        with channel:
            channel.settimeout(900)
            _send(channel, {"token": token, "method": method, "arguments": arguments})
            response = _receive(channel)
    except EOFError as exc:
        raise SharedOCRError("The local OCR process exited before replying.") from exc
    except (OSError, ValueError, RuntimeError) as exc:
        raise SharedOCRError("Could not communicate with the local OCR process.") from exc
    if not isinstance(response, dict) or not response.get("ok") or "result" not in response:
        raise SharedOCRError("The local OCR process could not complete the request.")
    return response["result"]


def recognize(image, **options):
    if isinstance(image, (str, os.PathLike)):
        path = Path(image)
        payload = {"format": "file", "suffix": path.suffix.lower(),
                   "data": base64.b64encode(path.read_bytes()).decode("ascii")}
    else:
        # Preserve ndarray channel order, dtype and shape without importing NumPy here.
        payload = {"format": "array", "shape": list(image.shape), "dtype": image.dtype.str,
                   "data": base64.b64encode(image.tobytes()).decode("ascii")}
    return request("recognize", image=payload, **options)


class Service(socketserver.ThreadingMixIn, socketserver.TCPServer):
    daemon_threads = True
    timeout = .5

    def __init__(self):
        self.token = os.urandom(32).hex()
        self.inference_lock = threading.Lock()
        self.activity_lock = threading.Lock()
        self.active = 0
        self.last_activity = time.monotonic()
        self.recorder = None
        self.calls = 0
        super().__init__(("127.0.0.1", 0), Handler)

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
                self.last_activity = time.monotonic()

    def idle(self):
        with self.activity_lock:
            return not self.active and time.monotonic() - self.last_activity > IDLE_SECONDS

    def dispatch(self, method, arguments):
        if method == "status":
            return {"pid": os.getpid(), "calls": self.calls,
                    "models": len(getattr(self.recorder, "_PIPELINES", {})),
                    "recognition_models": len(getattr(self.recorder, "_REC_PIPELINES", {}))}
        if method == "check":
            from ocr_runtime import require_ocr
            return require_ocr()
        if method not in ("inspect", "choose_device", "warmup", "recognize"):
            raise ValueError("Unknown shared OCR operation")
        if self.recorder is None:
            spec = importlib.util.spec_from_file_location("_rpa_shared_ocr_recorder", recorder_path())
            self.recorder = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = self.recorder
            spec.loader.exec_module(self.recorder)
        self.calls += 1
        if method == "inspect":
            return self.recorder.inspect_ocr_host()
        if method == "choose_device":
            return self.recorder.choose_ocr_device(**arguments)
        if method == "warmup":
            return self.recorder.warmup(**arguments)
        image = arguments.pop("image")
        data = base64.b64decode(image["data"], validate=True)
        if image["format"] == "array":
            import numpy as np
            dtype = np.dtype(image["dtype"])
            shape = image["shape"]
            if dtype.hasobject or len(shape) not in (2, 3) or any(type(v) is not int or v <= 0 for v in shape):
                raise ValueError("Unsupported OCR image array")
            array = np.frombuffer(data, dtype=dtype).reshape(shape)
            return self.recorder.recognize(array, **arguments)
        if image["format"] != "file" or image["suffix"] not in (".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp"):
            raise ValueError("Unsupported OCR image file")
        with tempfile.TemporaryDirectory(prefix="rpa-shared-ocr-image-") as directory:
            path = Path(directory) / ("image" + image["suffix"])
            path.write_bytes(data)
            return self.recorder.recognize(str(path), **arguments)


class Handler(socketserver.BaseRequestHandler):
    def handle(self):
        self.request.settimeout(30)
        try:
            request = _receive(self.request)
            if not isinstance(request, dict) or not isinstance(request.get("token"), str) or not hmac.compare_digest(request["token"], self.server.token):
                raise ValueError("Shared OCR authentication failed")
            arguments = request.get("arguments", {})
            if not isinstance(arguments, dict):
                raise ValueError("Invalid shared OCR arguments")
            with self.server.inference_lock, redirect_stdout(sys.stderr):
                result = self.server.dispatch(request.get("method"), arguments)
            response = {"ok": True, "result": result}
        except Exception as error:
            response = {"ok": False, "error": f"{type(error).__name__}: {error}"}
        try:
            _send(self.request, response)
        except (OSError, ValueError):
            pass


def serve(path):
    from shared_worker import locked
    os.environ["RPA_OCR_SERVICE_PROCESS"] = "1"
    with locked(path.with_suffix(".worker")):
        with Service() as service:
            with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as file:
                json.dump({"port": service.server_address[1], "token": service.token, "pid": os.getpid()}, file)
                temporary = Path(file.name)
            try:
                temporary.replace(path)
                while not service.idle():
                    service.handle_request()
            finally:
                path.unlink(missing_ok=True)
                temporary.unlink(missing_ok=True)


if __name__ == "__main__" and len(sys.argv) == 3 and sys.argv[1] == "--serve":
    serve(Path(sys.argv[2]))
