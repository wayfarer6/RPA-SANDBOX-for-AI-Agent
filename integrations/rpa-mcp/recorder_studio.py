"""Desktop-only recorder state, durable drafts, and OCR from the displayed framebuffer."""
import base64
import collections
import importlib
import io
import json
import math
import os
from pathlib import Path
import re
import shutil
import tempfile
import threading
import time
import uuid

from collection_store import list_collections, require_collection, set_member
from human_control import set_owner, status as operator_status

engine = importlib.import_module("gui_recorder-v7")
DRAFT = re.compile(r"[a-f0-9]{32}\Z")
STAMP = re.compile(r"\d{4}(?:-\d{2}){5}\Z")
EVENTS = {"key", "pointer", "credential", "virtual_keyboard_pause", "ocr_assert"}


def atomic_json(path, data):
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf-8", delete=False) as file:
        tmp = Path(file.name)
        try:
            json.dump(data, file, ensure_ascii=False)
            file.flush()
            os.fsync(file.fileno())
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


def read_events(path):
    if not path.is_file():
        return []
    if path.stat().st_size > 64 * 1024 * 1024:
        raise ValueError("This draft exceeds the recovery limit.")
    events = []
    with path.open("rb") as file:
        for row in file:
            if not row.endswith(b"\n"):
                break  # Ignore an incomplete final write.
            item = json.loads(row)
            if not isinstance(item, dict) or not isinstance(item.get("t"), (int, float)) or not math.isfinite(item["t"]):
                raise ValueError("The draft event log is invalid.")
            events.append(item)
    return events


def summary(events):
    labels = {"key": "Keyboard input", "pointer": "Pointer action", "credential": "Protected input",
              "ocr_assert": "Screen checkpoint", "virtual_keyboard_pause": "Manual keypad intervention"}
    steps = collections.deque(maxlen=80)
    pressed = 0
    for event in events:
        kind = event["type"]
        if kind == "pointer":
            previous, pressed = pressed, event["mask"]
            if not pressed or pressed == previous:
                continue
        elif kind == "key" and not event.get("down"):
            continue
        if kind not in labels:
            continue
        # Never return keysym, clipboard contents, coordinates of protected input, or expected OCR text.
        label = labels[kind]
        if kind == "credential":
            label += " · " + event["var_name"]
        if kind == "key" and steps and steps[-1]["label"] == label:
            continue
        steps.append({"time": round(event["t"], 1), "label": label})
    return list(steps)


class Capture(engine.Recorder):
    def __init__(self, folder):
        super().__init__(str(folder))
        self.mode_lock = threading.RLock()
        self.paused_since = None
        self.excluded = 0
        self.keys = set()
        self.buttons = 0
        atomic_json(folder / "capture.json", {"workflow": Path(self.outdir).name})

    def _rel_t_locked(self):
        return round(max(0, super()._rel_t_locked() - self.excluded), 4)

    def set_resolution(self, w, h):
        super().set_resolution(w, h)
        atomic_json(Path(self.base_dir) / "frame.json", {"resolution": [w, h]})

    def pause(self, enabled):
        with self.mode_lock:
            if self.active_credential:
                raise ValueError("End protected input first.")
            if self.keys or self.buttons:
                raise ValueError("Release keys and mouse buttons first.")
            if enabled and self.paused_since is None:
                with self.lock:
                    self._rel_t_locked()
                    self.paused_since = time.monotonic()
            if not enabled and self.paused_since is not None:
                self.excluded += time.monotonic() - self.paused_since
                self.paused_since = None

    def record_key(self, down, keysym, keycode=None):
        with self.mode_lock:
            if down:
                self.keys.add(keysym)
            else:
                self.keys.discard(keysym)
            if self.paused_since is None:
                super().record_key(down, keysym, keycode)

    def record_pointer(self, mask, x, y):
        with self.mode_lock:
            self.buttons = mask & 7
            if self.paused_since is None and not self.active_credential:
                super().record_pointer(mask, x, y)


def add_agent_entries(entries, root):
    if not root:
        return entries
    from isolated import UUID, read_private_json
    from sandbox_runtime import live_connection_info
    root = Path(root) / "sandboxes"
    if not root.is_dir() or root.is_symlink():
        return entries
    for workspace in sorted(root.iterdir()):
        if len(entries) >= 24:
            break
        if not UUID.fullmatch(workspace.name) or workspace.is_symlink() or not workspace.is_dir():
            continue
        try:
            identity = read_private_json(workspace / "identity.json")
            if identity.get("sandbox_id") != workspace.name:
                continue
            connection = live_connection_info(workspace)
            if connection.get("host") != "127.0.0.1":
                continue
        except (OSError, RuntimeError, ValueError, KeyError):
            continue
        entries.append({"id": str(len(entries)+1), "name": str(identity.get("sandbox_name", workspace.name)) + " · " + str(identity.get("agent_name", "Agent")),
                        "operator_workspace": str(workspace), "operator": True, **connection})
    return entries


class Studio:
    def __init__(self, viewer, entries, library, drafts):
        self.viewer = viewer
        self.entries = {str(item["id"]): dict(item) for item in entries}
        self.library = Path(library).resolve(strict=True)
        self.drafts = Path(drafts)
        self.drafts.mkdir(exist_ok=True, mode=0o700)
        if self.drafts.is_symlink() or not self.drafts.is_dir() or (os.name != "nt" and self.drafts.stat().st_mode & 0o077):
            raise ValueError("The recording draft directory is not private.")
        self.lock = threading.RLock()
        self.target_id = ""
        self.protect_input = ""
        self.capture = None
        self.proxy = None
        self.worker = None
        self.current = ""
        self.interrupted = False

    def _scoped(self, draft):
        if not DRAFT.fullmatch(draft):
            raise ValueError("Invalid recording draft.")
        folder = self.drafts / draft
        if folder.is_symlink() or not folder.is_dir():
            raise ValueError("Recording draft no longer exists.")
        marker = json.loads((folder / "capture.json").read_text(encoding="utf-8"))
        stamp = marker["workflow"]
        if not STAMP.fullmatch(stamp):
            raise ValueError("Invalid draft identifier.")
        capture = folder / stamp
        if capture.is_symlink() or not capture.is_dir():
            raise ValueError("Recording draft has no files.")
        return folder, capture

    def start(self, target_id):
        if self.capture:
            raise ValueError("Stop the current recording before switching desktops.")
        target = self.entries[target_id]
        operator = target.get("operator_workspace")
        if operator and not operator_status(operator)["human_control"]:
            raise ValueError("Take control before recording this agent sandbox.")
        current = uuid.uuid4().hex
        folder = self.drafts / current
        folder.mkdir(mode=0o700)
        capture = Capture(folder)
        owner = self

        class StudioProxy(engine.Proxy):
            def _handle(self, client):
                try:
                    super()._handle(client)
                finally:
                    threading.Thread(target=owner.disconnected, args=(self,), daemon=True).start()

        proxy = StudioProxy(capture, 0, target["host"], target["port"])
        port = proxy.bind()
        self.capture, self.proxy = capture, proxy
        self.current, self.target_id = current, target_id
        self.protect_input = ""
        self.interrupted = False
        self.worker = threading.Thread(target=proxy.serve, daemon=True)
        self.worker.start()
        self.viewer.set_entries([dict(item, host="127.0.0.1", port=port) if key == target_id else item
                                 for key, item in self.entries.items()])
        return self.state()

    def disconnected(self, proxy):
        with self.lock:
            if self.proxy is proxy and not proxy.stop.is_set():
                self.stop(interrupted=True)

    def stop(self, interrupted=False):
        if not self.capture:
            return self.state()
        capture, proxy, worker = self.capture, self.proxy, self.worker
        self.capture = self.proxy = self.worker = None
        self.interrupted = interrupted
        self.target_id = ""
        self.protect_input = ""
        proxy.stop.set()
        proxy.close_all()
        self.viewer.set_entries(list(self.entries.values()))
        worker.join(timeout=2)
        for session in list(proxy.threads):
            session.join(timeout=2)
        finished = False
        try:
            result = capture.finalize()
            finished = result is not None
        finally:
            if finished:
                atomic_json(Path(capture.base_dir) / "finished.json", {"interrupted": interrupted})
            elif not capture.events:
                shutil.rmtree(capture.base_dir, ignore_errors=True)
                self.current = ""
        return self.state()

    def state(self):
        if self.capture:
            cap = self.capture
            with cap.lock:
                steps = summary(cap.events[-600:])
                count = len(cap.events)
                resolution = [cap.screen_w, cap.screen_h] if cap.resolution_detected else None
            return {"phase": "protected" if self.protect_input else "paused" if cap.paused_since is not None else "recording",
                    "target": self.target_id, "steps": steps, "events": count, "resolution": resolution}
        return {"phase": "idle", "recent": self.current, "interrupted": self.interrupted}

    def drafts_list(self):
        results = []
        for folder in sorted(self.drafts.iterdir(), key=lambda entry: entry.stat().st_mtime, reverse=True)[:100]:
            if folder.name == self.current and self.capture:
                continue
            try:
                draft, source = self._scoped(folder.name)
                events = [event for event in read_events(source / "events.jsonl") if event["type"] in EVENTS]
                if events:
                    status = "interrupted" if not (draft / "finished.json").exists() or json.loads(
                        (draft / "finished.json").read_text())["interrupted"] else "ready"
                    results.append({"id": folder.name, "time": source.name, "steps": summary(events),
                                    "events": len(events), "status": status})
            except (OSError, ValueError, KeyError, TypeError):
                continue
        return {"drafts": results, "collections": [{"id": c["id"], "title": c["title"]}
                                                     for c in list_collections(str(self.library))]}

    def publish(self, data):
        draft_id = str(data["draft"])
        draft, source = self._scoped(draft_id)
        collection = str(data.get("collection", ""))
        title = str(data["title"]).strip()
        target_app = str(data.get("targetApp", "")).strip()
        if not title or len(title) > 140 or len(target_app) > 140:
            raise ValueError("Use a workflow name and up to 140 characters per field.")
        if collection:
            require_collection(str(self.library), collection)
        events = read_events(source / "events.jsonl")
        playable = [event for event in events if event["type"] in EVENTS]
        if not playable:
            raise ValueError("This draft has no captured actions.")
        if not (draft / "frame.json").exists():
            raise ValueError("The draft has no confirmed framebuffer size.")
        w, h = json.loads((draft / "frame.json").read_text())["resolution"]
        credentials = {}
        ocr_regions = {}
        for event in events:
            kind = event["type"]
            if kind == "credential":
                name = event["var_name"]
                credentials[name] = {"var": name, "type": event["cred_type"], "label": event["label"],
                                     "env": f"RPA_VAR_{name}", "used_vkbd": event["used_vkbd"]}
            elif kind == "ocr_region":
                ocr_regions[event["name"]] = {key: value for key, value in event.items() if key not in ("type", "t")}
        stamp = source.name
        destination = self.library / stamp
        if destination.exists() or destination.is_symlink():
            if destination.is_symlink() or json.loads((destination / "meta.json").read_text()).get("studio_draft") != draft_id:
                raise ValueError("A workflow with this timestamp already exists. The draft was retained.")
        else:
            with tempfile.TemporaryDirectory(prefix=".rpa-publish-", dir=self.library) as temporary:
                rec = engine.Recorder(temporary, metadata={"title": title, "target_app": target_app})
                # The runtime normally derives its filename from a new timestamp. Publish under the
                # reserved draft name so a retry after a collection error cannot duplicate it.
                rec.fp.close()
                stage = Path(temporary) / stamp
                if Path(rec.outdir) != stage:
                    Path(rec.outdir).rename(stage)
                rec.outdir = str(stage)
                rec.fp = (stage / "events.jsonl").open("wb")
                for event in events:
                    rec.fp.write((json.dumps(event, ensure_ascii=False) + "\n").encode())
                rec.events = playable
                rec.set_resolution(w, h)
                rec.credentials = list(credentials.values())
                rec.ocr_regions = ocr_regions
                rec.finalize(extra={"studio_draft": draft_id, "verification": "unverified"})
                if destination.exists() or destination.is_symlink():
                    raise ValueError("A workflow with this timestamp already exists. The draft was retained.")
                stage.rename(destination)
        if collection:
            set_member(str(self.library), collection, stamp, "add")
        shutil.rmtree(draft)
        if self.current == draft_id:
            self.current = ""
        try:
            engine.save_script_index(str(self.library))
        except (OSError, ValueError):
            pass
        return {"workflow": stamp, "verification": "unverified"}

    def checkpoint(self, data):
        cap = self.capture
        if cap is None or cap.paused_since is not None or self.protect_input:
            raise ValueError("Screen checks require active, unprotected recording.")
        frame, box = data["frame"], data["box"]
        if (not cap.resolution_detected or frame != [cap.screen_w, cap.screen_h] or
                not isinstance(box, list) or len(box) != 4 or not all(type(value) is int for value in box)):
            raise ValueError("The desktop size changed. Select the region again.")
        x, y, w, h = box
        if min(x, y) < 0 or min(w, h) < 3 or x + w > frame[0] or y + h > frame[1]:
            raise ValueError("Choose a region inside the desktop image.")
        expected = str(data.get("expected", "")).strip()
        language = data.get("language")
        if language not in ("en", "ko") or not expected or len(expected) > 220:
            raise ValueError("Enter expected text and choose English or Korean.")
        from PIL import Image
        raw = base64.b64decode(data["png"], validate=True)
        if len(raw) > 4 * 1024 * 1024 or w * h > 4_000_000:
            raise ValueError("Choose a smaller OCR region.")
        with Image.open(io.BytesIO(raw), formats=["PNG"]) as image:
            if image.size != (w, h):
                raise ValueError("The selection does not match the captured image.")
            # A short-lived private file is needed by the existing OCR backends.
            with tempfile.TemporaryDirectory(prefix="rpa-ocr-") as folder:
                png = Path(folder) / "crop.png"
                image.save(png)
                try:
                    lines = engine.recognize(str(png), languages=[language], min_confidence=0.45)
                except Exception:
                    return {"verdict": "unavailable", "box": box}
        normalize = lambda text: "".join(text.casefold().split())
        found = normalize(expected) in normalize(" ".join(item["text"] for item in lines))
        if found and data.get("add") is True:
            result = cap.add_ocr_region(f"Screen check {len(cap.ocr_regions) + 1}", x, y, w, h,
                                        expected_text=expected, languages=[language], min_confidence=0.45)
            if result["bbox"] != box:
                raise ValueError("The desktop size changed. Select the region again.")
        return {"verdict": "matched" if found else "not_matched", "box": box}

    def action(self, data):
        with self.lock:
            action = data["action"]
            if action in ("control_state", "takeover", "release"):
                target = self.entries[str(data["id"])]
                root = target.get("operator_workspace")
                if not root:
                    raise ValueError("This is not an agent-owned sandbox.")
                if action == "control_state":
                    return operator_status(root)
                if self.capture:
                    raise ValueError("Stop the current recording before changing control.")
                return set_owner(root, action == "takeover")
            if action == "state":
                return self.state()
            if action == "drafts":
                return self.drafts_list()
            if action in ("save", "discard"):
                if self.capture and self.current == data["draft"]:
                    raise ValueError("Stop recording before reviewing the draft.")
                if action == "save":
                    return self.publish(data)
                draft, _ = self._scoped(data["draft"])
                shutil.rmtree(draft)
                if self.current == data["draft"]:
                    self.current = ""
                return {"discarded": True}
            if action == "start":
                return self.start(str(data["id"]))
            if action == "stop":
                return self.stop()
            if not self.capture:
                raise ValueError("Start a recording first.")
            if action in ("pause", "resume"):
                self.capture.pause(action == "pause")
            elif action == "protect":
                var = str(data["var"])
                if not re.fullmatch(r"[A-Z][A-Z0-9_]{0,63}", var):
                    raise ValueError("Use a variable like LOGIN_PASSWORD.")
                with self.capture.mode_lock:
                    if self.capture.paused_since is not None or self.protect_input or self.capture.keys or self.capture.buttons:
                        raise ValueError("Resume capture and release inputs before using protected input.")
                    self.capture.begin_credential("pw", var)
                    self.protect_input = var
            elif action == "unprotect":
                with self.capture.mode_lock:
                    if self.capture.keys or self.capture.buttons:
                        raise ValueError("Release keys and mouse buttons before ending protected input.")
                    self.capture.end_credential()
                    self.protect_input = ""
            elif action == "ocr":
                return self.checkpoint(data)
            else:
                raise ValueError("Unknown recorder action.")
            return self.state()
