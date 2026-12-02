"""Host the recorder's browser toolbar and replay controls for VS Code."""

import importlib
import json
import os
from pathlib import Path
import secrets
import sqlite3
import subprocess
import sys
import threading
from types import SimpleNamespace

from collection_store import create_collection, list_collections, require_collection, set_member
from ocr_runtime import require_ocr
from pipelines import save_run

engine = importlib.import_module("gui_recorder-v7")


def send(**message):
    print(json.dumps(message, ensure_ascii=True), flush=True)


def text_var(value):
    return SimpleNamespace(get=lambda: str(value))


class WorkspaceToolbar(engine.RecorderGUI):
    """Reuse the GUI's web operations with an extension-owned session and no Tk widgets."""

    def __init__(self, directory, config, stop):
        self.base_dir = str(directory)
        self.stop_session = stop
        self.root = SimpleNamespace(after=lambda _delay, callback: callback())
        self.host, self.port = config["host"], config["port"]
        self._session_env = os.environ.copy()
        self.password = config.get("password", self._session_env.get("VNC_PASSWORD", ""))
        self.speed, self.scale = config.get("speed", engine.DEFAULT_REPLAY_SPEED), config.get("scale", 1.0)
        self.ocr_retries = config.get("ocrRetries")
        self.var_host, self.var_port = text_var(self.host), text_var(self.port)
        self.var_pass, self.var_scale, self.var_script = text_var(self.password), text_var(self.scale), text_var("")
        self.selected_script = ""
        self.selected_script_info = None
        self._idle_draft_metadata = {}
        self._idle_ocr_regions = {}
        self._scripts_cache = []
        self._scripts_cache_ts = 0.0
        self._last_cua_handover = None
        self._last_replay_result = None
        self._vkbd_pause_lock = threading.Lock()
        self._reset_vkbd_pause_state()
        self.replay_lock = threading.Lock()
        self.replay_process = None
        self.is_recording = False
        self.is_replaying = False
        self.recorder = None
        self.proxy = None

    def log_msg(self, message):
        print(message, file=sys.stderr, flush=True)

    def _load_meta_fields(self, _metadata):
        pass

    def _ensure_interactive_novnc_on_pause(self):
        pass  # The browser toolbar switches the connected viewer out of view-only mode.

    def _script(self, path):
        if not path:
            return ""
        candidate = (Path(self.base_dir) / path).resolve()
        if not candidate.is_relative_to(self.base_dir) or candidate.suffix.lower() != ".py":
            raise ValueError("Choose a Python replay script inside the recordings folder.")
        return str(candidate)

    def _set_selected_script(self, path):
        self.selected_script_info = engine.inspect_rpa_script(self._script(path), base_dir=self.base_dir)
        self.selected_script = self.selected_script_info["path"]
        return self.selected_script_info

    def web_select_script(self, path):
        return super().web_select_script(self._script(path))

    def web_browse_script(self):
        raise ValueError("Choose a recording from the script list or enter a path within the recordings folder.")

    def web_save_script_metadata(self, data=None):
        data = dict(data or {})
        target = data.get("target")
        if target and target != "__recording__":
            data["target"] = self._script(target)
        return super().web_save_script_metadata(data)

    def web_export_script_index(self, _output_path=None):
        return super().web_export_script_index()

    def web_connect_screen(self, view_only=False):
        return {"novnc_port": 0, "view_only": bool(view_only), "target": f"{self.host}:{self.port}"}

    def web_list_collections(self):
        return list_collections(self.base_dir)

    def web_create_collection(self, data):
        return create_collection(self.base_dir, data.get("title"), data.get("target_app", ""), data.get("description", ""))

    def web_collection_member(self, data):
        return set_member(self.base_dir, data.get("collection_id"), data.get("workflow"), data.get("action"))

    def web_stop_recording(self):
        self.stop_session.set()

    def _replay_environment(self):
        return self._session_env

    def web_start_replay(self, script_path=None, vars_dict=None, ocr_retries=None):
        with self.replay_lock:
            return super().web_start_replay(self._script(script_path), vars_dict, ocr_retries)

    def replay_selected(self, script_path=None, vars_dict=None, open_browser=False, ocr_retries=None):
        self._set_selected_script(script_path)
        self._reset_vkbd_pause_state()
        self._last_cua_handover = None
        self._last_replay_result = engine._web_replay_result(None)
        self.is_replaying = True
        args = [
            sys.executable, engine.__file__, "--exec-replay", script_path,
            "--host", self.host, "--port", str(self.port),
            "--speed", str(self.speed), "--scale", str(self.scale),
        ]
        # Older recordings have no --ocr-retries option.
        retries = self.ocr_retries if ocr_retries is None else ocr_retries
        if retries is not None and engine._extract_script_literals(script_path).get("OCR_REGIONS") is not None:
            args.extend(["--ocr-retries", str(retries)])
        environment = self._replay_environment().copy()
        environment["RPA_REPLAY_VARS_JSON"] = json.dumps({
            str(key): str(value) for key, value in (vars_dict or {}).items() if key and value not in ("", None)
        })
        environment["VNC_PASSWORD"] = self.password
        environment["RPA_CONTROL_URL"] = self.control_url
        environment["RPA_RECORDER_FILE"] = engine.__file__
        # This entry point is the human-facing recorder/replay toolbar, not an MCP call.
        title = self.selected_script_info.get("title") or Path(script_path).stem

        def log_run(code):
            try:
                save_run(Path(self.base_dir), title, {"exit_code": code, "workflow": Path(script_path).stem},
                         actor={"kind": "manual"})
            except (OSError, ValueError):
                self.log_msg("Could not save the manual replay to Run History.")

        try:
            self.replay_process = subprocess.Popen(
                args, env=environment, cwd=Path(script_path).parent,
                stdin=subprocess.DEVNULL, stdout=sys.stderr, stderr=sys.stderr,
            )
        except (OSError, ValueError):
            self.is_replaying = False
            self._last_replay_result = engine._web_replay_result(1)
            log_run(1)
            raise

        process = self.replay_process

        def wait_for_replay():
            code = process.wait()
            log_run(code)
            with self.replay_lock:
                self._last_replay_result = engine._web_replay_result(code)
                self.is_replaying = False
                self.replay_process = None
            self.log_msg(f"Replay exit code: {code}")

        threading.Thread(target=wait_for_replay, daemon=True).start()

    def close_replay(self):
        with self.replay_lock:
            process = self.replay_process
            if process and process.poll() is None:
                process.terminate()
        if process:
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


class RecordingSession:
    def __init__(self, config):
        root = Path(config["directory"])
        if not root.is_absolute() or not root.is_dir():
            raise ValueError("Choose an existing recordings folder.")
        if config.get("browser", True):
            from novnc import server_path
        else:
            server_path = None
        self.stop = threading.Event()
        self.toolbar = WorkspaceToolbar(root.resolve(), config, self.stop)
        self.thread = None
        self.port = None
        self.url = None
        self.mode = config.get("mode", "record")
        self.collection_id = config.get("collection_id") or ""
        if self.collection_id:
            require_collection(root, self.collection_id)
        self.closed = False
        self.result = None
        toolbar = self.toolbar
        try:
            file_target = (toolbar.host, toolbar.port)
            target = file_target
            if self.mode == "record":
                metadata = dict(config["metadata"])
                if isinstance(metadata.get("preconditions"), str):
                    metadata["preconditions"] = metadata["preconditions"].splitlines()
                toolbar.recorder = engine.Recorder(toolbar.base_dir, display_scale=toolbar.scale, metadata=metadata)
                toolbar.proxy = engine.Proxy(toolbar.recorder, 0, *target)
                self.port = toolbar.proxy.bind()
                self.thread = threading.Thread(target=toolbar.proxy.serve, daemon=True)
                self.thread.start()
                toolbar.is_recording = True
                target = ("127.0.0.1", self.port)
            if server_path:
                toolbar.web_server = engine.RpaWebServer(toolbar, listen_port=0, novnc_port=0,
                    web_assets=server_path, web_target=target, web_token=secrets.token_urlsafe(32),
                    web_password=toolbar.password, file_target=file_target)
                toolbar.web_server.start()
                toolbar.control_url = toolbar.web_server.control_url()
                self.url = toolbar.web_server.browser_url("")
        except BaseException:
            self.close()
            raise

    def close(self):
        if self.closed:
            return self.result
        self.closed = True
        toolbar = self.toolbar
        toolbar.close_replay()
        if getattr(toolbar, "web_server", None):
            toolbar.web_server.stop()
        proxy = toolbar.proxy
        if proxy:
            proxy.stop.set()
            proxy.close_all()
            if self.thread:
                self.thread.join(timeout=3)
                for worker in proxy.threads:
                    worker.join(timeout=6)
        if toolbar.recorder:
            result = toolbar.recorder.finalize(extra={
                "resync": proxy.resync,
                "pending_bytes_at_stop": proxy.pending_bytes_at_stop,
                "unsupported": proxy.unsupported,
            })
            if result:
                self.result = {"path": str(Path(result["dir"]) / f"{result['name']}.py"),
                               "events": result["events"], "workflow": result["name"]}
                if self.collection_id:
                    try:
                        set_member(toolbar.base_dir, self.collection_id, result["name"], "add")
                        self.result["collection_id"] = self.collection_id
                    except (ValueError, OSError, sqlite3.Error) as exc:
                        self.result["collection_error"] = str(exc)
        return self.result


def record(config):
    # Electron can start a viewer or an input-only recording without prewarming OCR.
    # OCR actions still invoke their own checks; this does not disable saved assertions.
    if config.get("ocr_optional") is not True:
        device = require_ocr()
        print(f"OCR runtime ready ({device}).", file=sys.stderr)
    session = RecordingSession(config)
    try:
        send(event="started", port=session.port, url=session.url)
        threading.Thread(target=lambda: (os.read(sys.stdin.fileno(), 1), session.stop.set()), daemon=True).start()
        session.stop.wait()
    finally:
        result = session.close()
    if result:
        send(event="saved", **result)
    elif session.mode == "record":
        send(event="empty")
    else:
        send(event="closed")


if __name__ == "__main__":
    try:
        if len(sys.argv) == 3 and sys.argv[1] == "--collections":
            print(json.dumps(list_collections(sys.argv[2]), ensure_ascii=True))
        else:
            record(json.loads(sys.stdin.buffer.readline()))
    except (ImportError, OSError, RuntimeError, TypeError, ValueError, KeyError, sqlite3.Error) as exc:
        send(event="error", message=str(exc))
        sys.exit(1)
