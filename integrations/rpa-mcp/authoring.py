"""MCP recording control and text-first OCR on the configured VNC target."""

import base64
from functools import partial
from hashlib import sha256
import io
from pathlib import Path
import os
import re
import socket
import struct
import webbrowser
import sys
from tempfile import TemporaryDirectory
import threading
import time
from uuid import uuid4

from ocr_runtime import require_ocr
from ocr_service import SharedOCRError
from record import RecordingSession, engine

# Recorder/proxy threads must never write onto the MCP JSON-RPC stream.
engine.print = partial(print, file=sys.stderr)
VARIABLE = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,63}")
MAX_PIXELS = 16_777_216


def config(root=None):
    return {"directory": str(root), "host": os.environ.get("RPA_VNC_HOST", "127.0.0.1"),
            "port": int(os.environ.get("RPA_VNC_PORT", "5900"))}


def capture(target):
    with TemporaryDirectory() as tmp:
        path = str(Path(tmp) / "screen.png")
        _, width, height = engine.capture_vnc_framebuffer(
            target["host"], target["port"], os.environ.get("VNC_PASSWORD", ""), output_png=path,
        )
        if width * height > MAX_PIXELS:
            raise ValueError("VNC screen is too large.")
        return Path(path).read_bytes(), width, height


def box(value, width, height):
    if (not isinstance(value, list) or len(value) != 4
            or any(type(v) is not int for v in value)):
        raise ValueError("bbox must contain four integer framebuffer values: x, y, width, height.")
    x, y, w, h = value
    if min(x, y) < 0 or min(w, h) < 1 or x + w > width or y + h > height:
        raise ValueError("bbox must be inside the captured VNC framebuffer.")
    return value


def ocr_languages(args):
    languages = args.get("languages", ["ko", "en"])
    if not isinstance(languages, list) or not languages or any(
        not isinstance(lang, str)
        or (not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,34}", lang) if sys.platform == "darwin" else lang not in engine.MODELS)
        for lang in languages
    ):
        raise ValueError("Choose supported OCR language codes (for example ko, en, es or ar).")
    return tuple(languages)


def screen_result(frame, args):
    from PIL import Image

    png, width, height = frame
    x, y, w, h = box(args.get("bbox", [0, 0, width, height]), width, height)
    result = {"width": width, "height": height, "bbox": [x, y, w, h]}
    include_image = args.get("include_image", False)
    use_ocr = args.get("ocr", True)
    if type(include_image) is not bool or type(use_ocr) is not bool:
        raise ValueError("ocr and include_image must be booleans.")
    if [x, y, w, h] != [0, 0, width, height]:
        with Image.open(io.BytesIO(png)) as image:
            output = io.BytesIO()
            image.crop((x, y, x + w, y + h)).save(output, format="PNG")
            png = output.getvalue()
    if use_ocr:
        languages = ocr_languages(args)
        try:
            try:
                require_ocr()
            except (OSError, RuntimeError, ImportError) as exc:
                raise SharedOCRError("The local OCR backend could not start.") from exc
            with TemporaryDirectory() as tmp:
                path = Path(tmp) / "region.png"
                path.write_bytes(png)
                raw_lines = engine._dedupe_ocr_lines(
                    engine.recognize(str(path), languages=languages, allow_rec_fallback=True)
                )
        except SharedOCRError as exc:
            if not include_image:
                raise RuntimeError("OCR is unavailable. Use ocr=false and include_image=true for a screen image.") from exc
            result.update(ocr_status="unavailable", verification="unverified",
                          ocr_error="The local OCR process could not complete the request.")
            return result, base64.b64encode(png).decode("ascii")
        else:
            result["lines"] = [
                {"text": str(line.get("text", "")), "confidence": float(line.get("confidence", 0)),
                 "xyxy": [int(value) for value in (line.get("xyxy") or [])], "language": line.get("language")}
                for line in raw_lines
            ]
            result["text"] = "\n".join(str(line.get("text", "")) for line in result["lines"])
        result["ocr_coordinates"] = "xyxy relative to bbox origin"
    return result, base64.b64encode(png).decode("ascii") if include_image else None


class Authoring:
    def __init__(self):
        self.lock = threading.RLock()
        self.session = None
        self.id = None
        self.snapshot = None
        self.last_saved = None
        self.connected = False

    def _active(self, args):
        if not self.session or args.get("session_id") != self.id:
            raise ValueError("No active recording with that session_id.")
        return self.session.toolbar.recorder

    def _close(self):
        with self.lock:
            if not self.session:
                return self.last_saved
            if self.connected:
                engine.disconnect_vnc()
            self.connected = False
            self.snapshot = None
            session, self.session = self.session, None
            self.last_saved = session.close() or {"events": 0}
            return self.last_saved

    close = _close

    def _watch(self, session):
        session.stop.wait()
        with self.lock:
            if self.session is session:
                try:
                    self._close()
                except Exception as exc:
                    print(f"Recording close failed: {exc}", file=sys.stderr)

    def start(self, root, args):
        if self.session:
            raise ValueError("Stop the active recording before starting another.")
        metadata = {}
        for field in ("title", "description", "target_app", "tags", "preconditions"):
            value = args.get(field, "")
            if not isinstance(value, str) or len(value) > 4000:
                raise ValueError(f"{field} must be text of at most 4000 characters.")
            metadata[field] = value
        browser = args.get("browser", True)
        if type(browser) is not bool:
            raise ValueError("browser must be a boolean.")
        manual = args.get("open_browser", False)
        if type(manual) is not bool or (manual and not browser):
            raise ValueError("open_browser must be boolean and requires browser=true.")
        if manual:
            if os.environ.get("RPA_ISOLATED_WORKER") == "1":
                raise ValueError("Use the operator Studio for a private sandbox.")
            target = config(root)
            try:
                with socket.create_connection((target["host"], target["port"]), timeout=4) as probe:
                    if probe.makefile("rb").read(4) != b"RFB ":
                        raise ValueError("The configured target is not a VNC desktop.")
            except OSError as exc:
                raise ValueError("Start the configured VNC desktop before recording.") from exc
        self.session = RecordingSession(dict(config(root), metadata=metadata, browser=browser, collection_id=args.get("collection_id")))
        self.id = uuid4().hex
        self.last_saved = None
        threading.Thread(target=self._watch, args=(self.session,), daemon=True).start()
        result = {"session_id": self.id, "browser_url": self.session.url,
                  "target": f"{self.session.toolbar.host}:{self.session.toolbar.port}"}
        if manual:
            try:
                opened = webbrowser.open(self.session.url, new=2)
            except (OSError, webbrowser.Error):
                opened = False
            result["browser_open_requested"] = bool(opened)
            if opened:
                result.pop("browser_url")
            result["guidance"] = ("Demonstrate clicks and typing inside the recorder. "
                                  "Use protected input for secrets. Stop and review before replay.")
        return result

    def _frame(self, args, recorder):
        if recorder.active_credential:
            raise ValueError("Screen output is disabled during credential entry.")
        frame = capture(config())
        recorder.set_resolution(*frame[1:])
        frame_id = sha256(frame[0]).hexdigest()
        self.snapshot = (frame_id, len(recorder.events), frame)
        result, image = screen_result(frame, args)
        result["frame_id"] = frame_id
        return result, image

    def _region(self, args, recorder):
        if recorder.active_credential:
            raise ValueError("Finish credential entry before editing a region.")
        if not self.snapshot or args.get("frame_id") != self.snapshot[0] or len(recorder.events) != self.snapshot[1]:
            raise ValueError("Capture the current recording screen again before selecting a region.")
        frame = self.snapshot[2]
        bbox = box(args.get("bbox"), *frame[1:])
        if args["kind"] == "ocr":
            name = args.get("name", "ocr_check")
            expected = args.get("expected_text", "")
            variable = args.get("variable", "")
            if not expected and not variable:
                raise ValueError("Set expected_text or a credential variable for the OCR checkpoint.")
            if variable and (not isinstance(variable, str) or not VARIABLE.fullmatch(variable)):
                raise ValueError("Use an ASCII credential variable name.")
            if not isinstance(name, str) or not isinstance(expected, str):
                raise ValueError("name and expected_text must be strings.")
            saved = recorder.add_ocr_region(name, *bbox, expected_text=expected, var_name=variable,
                                            mask_secret=bool(variable), languages=ocr_languages(args))
        elif args["kind"] == "virtual_keyboard":
            name = args.get("name", "virtual_keyboard")
            if not isinstance(name, str):
                raise ValueError("name must be a string.")
            pause = args.get("pause", False)
            if type(pause) is not bool:
                raise ValueError("pause must be a boolean.")
            variable = args.get("variable", "")
            if variable and (not isinstance(variable, str) or not VARIABLE.fullmatch(variable)):
                raise ValueError("Use an ASCII credential variable name.")
            saved = recorder.add_vkbd_region(name, *bbox)
            if pause:
                recorder.record("virtual_keyboard_pause", region_name=saved["name"], var_name=variable)
        else:
            raise ValueError("kind must be ocr or virtual_keyboard.")
        return {"region": saved}

    def _connect(self, recorder):
        if self.connected and engine._sock is not None:
            recorder.set_resolution(engine._remote_w, engine._remote_h)
            engine.set_source_resolution(engine._remote_w, engine._remote_h)
            return
        target = config()
        engine.connect_vnc(target["host"], target["port"], os.environ.get("VNC_PASSWORD", ""))
        self.connected = True
        recorder.set_resolution(engine._remote_w, engine._remote_h)
        engine.set_source_resolution(engine._remote_w, engine._remote_h)
        engine.set_display_scale(1.0)

    def _send(self, recorder, operation):
        self._connect(recorder)
        transport = engine._send

        def send(packet):
            # Reuse the recorder callbacks synchronously. A secret key release
            # cannot arrive after the mask closes, as it can across a proxy.
            transport(packet)
            if len(packet) == 8 and packet[0] == engine.MSG_KEY_EVENT:
                _, down, _, keysym = struct.unpack(">BBHI", packet)
                recorder.record_key(down, keysym)
            elif len(packet) == 6 and packet[0] == engine.MSG_POINTER_EVENT:
                _, mask, x, y = struct.unpack(">BBHH", packet)
                recorder.record_pointer(mask, x, y)

        engine._send = send
        try:
            operation()
        finally:
            engine._send = transport
            self.snapshot = None

    def _input(self, args, recorder):
        if recorder.active_credential:
            raise ValueError("Finish the browser's credential entry before sending agent input.")
        action = args.get("action")
        if action in ("move", "click", "scroll"):
            self._connect(recorder)
            x, y = args.get("x"), args.get("y")
            box([x, y, 1, 1], recorder.screen_w, recorder.screen_h)
            if action == "move":
                operation = lambda: engine.mouse_move(x, y)
            elif action == "click":
                button = args.get("button", 1)
                if type(button) is not int or button not in (1, 2, 3):
                    raise ValueError("button must be 1, 2 or 3.")
                operation = lambda: engine.mouse_click(x, y, button)
            else:
                delta = args.get("delta")
                if type(delta) is not int or not 1 <= abs(delta) <= 20:
                    raise ValueError("delta must be an integer from -20 to 20, excluding 0.")

                def operation():
                    for _ in range(abs(delta)):
                        engine._send(struct.pack(">BBHH", engine.MSG_POINTER_EVENT, 8 if delta < 0 else 16, x, y))
                        engine.mouse_up(x, y)
        elif action == "key":
            keys = args.get("keys")
            if not isinstance(keys, list) or not 1 <= len(keys) <= 5 or any(
                type(k) is not int or not 0 < k <= 0x1FFFFFF for k in keys
            ):
                raise ValueError("keys must be a list of one to five RFB keysyms.")

            def operation():
                pressed = []
                try:
                    for key in keys:
                        engine.key_down(key)
                        pressed.append(key)
                    time.sleep(0.025)
                finally:
                    for key in reversed(pressed):
                        engine.key_up(key)
        elif action == "text":
            text = args.get("text")
            if not isinstance(text, str) or not 1 <= len(text) <= 1000:
                raise ValueError("text must be nonempty and at most 1000 characters.")
            operation = lambda: engine.type_text(text)
        else:
            raise ValueError("Choose move, click, scroll, key or text.")
        self._send(recorder, operation)
        return {"action": action, "events": len(recorder.events)}

    def _credential(self, args, recorder):
        variable = args.get("variable")
        kind = args.get("kind")
        if not isinstance(variable, str) or not VARIABLE.fullmatch(variable):
            raise ValueError("Use an ASCII credential variable name.")
        if kind not in ("id", "pw", "email", "pin", "token", "secret", "otp"):
            raise ValueError("Choose a supported credential type.")
        if recorder.active_credential:
            raise ValueError("Finish the browser's credential entry first.")
        value = engine.resolve_credential(variable, kind)
        if not value or len(value) > 1000 or any(ord(ch) < 32 for ch in value):
            raise ValueError(f"Credential {variable} must be nonempty, up to 1000 characters and on one line.")
        def operation():
            recorder.begin_credential(kind, variable)
            try:
                engine.type_text(value)
            finally:
                recorder.end_credential()
        self._send(recorder, operation)
        return {"variable": variable, "kind": kind, "recorded": True}

    def call(self, name, root, args):
        with self.lock:
            if name == "rpa_record_start":
                return self.start(root, args), None
            if name == "rpa_read_screen":
                if self.session and self.session.toolbar.recorder.active_credential:
                    raise ValueError("Screen output is disabled during credential entry.")
                return screen_result(capture(config()), args)
            if name == "rpa_record_stop" and args.get("session_id") == self.id and self.id is not None:
                if self.session:
                    self.session.stop.set()
                return self._close(), None
            recorder = self._active(args)
            if name == "rpa_record_screen":
                return self._frame(args, recorder)
            if name == "rpa_record_preview_region":
                if recorder.active_credential or not self.snapshot or args.get("frame_id") != self.snapshot[0] or len(recorder.events) != self.snapshot[1]:
                    raise ValueError("Capture the current recording screen again before previewing a region.")
                return screen_result(self.snapshot[2], args)
            if name == "rpa_record_save_region":
                return self._region(args, recorder), None
            if name == "rpa_record_input":
                return self._input(args, recorder), None
            if name == "rpa_record_credential":
                return self._credential(args, recorder), None
            raise ValueError("Unknown recording tool.")
