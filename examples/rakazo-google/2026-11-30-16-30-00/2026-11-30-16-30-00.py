"""Open the public Google home page using the approved VNC browser."""

import argparse
import importlib
import importlib.util
import os
import re
import sys
import time
from pathlib import Path

URL = "https://www.google.com/"
HOST_LABEL = re.compile(r"(?:https://)?(?:www\.)?google\.com/?", re.IGNORECASE)
SEARCH_LABEL = re.compile(
    r"google\s*search|i.?m feeling lucky|google\s*검색", re.IGNORECASE
)


def recorder():
    if "gui_recorder" in sys.modules:
        return sys.modules["gui_recorder"]
    configured = os.environ.get("RPA_RECORDER_FILE")
    if configured:
        path = Path(configured).expanduser().resolve()
        sys.path.insert(0, str(path.parent))
        spec = importlib.util.spec_from_file_location("gui_recorder", path)
        if spec is None or spec.loader is None:
            raise RuntimeError("RPA_RECORDER_FILE must point to the recorder Python file.")
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        return module
    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "sample-rpa"))
    return importlib.import_module("gui_recorder-v7")


def homepage_visible(rows):
    origin_visible = search_visible = False
    for row in rows:
        label = row["text"].strip()
        top = row["xyxy"][1]
        if top < 125 and HOST_LABEL.fullmatch(label):
            origin_visible = True
        if top >= 125 and SEARCH_LABEL.search(label):
            search_visible = True
    return origin_visible and search_visible


def replay(vnc, host, port, password, speed):
    vnc.connect_vnc(host, port, password)
    try:
        vnc.key_down(0xFFE3)  # Left Ctrl, the Linux guest's modifier.
        try:
            vnc.key_press(ord("l"))
        finally:
            vnc.key_up(0xFFE3)
        time.sleep(0.5)
        vnc.type_text(URL, delay=0.05 / speed)
        vnc.key_press(0xFF0D)  # Enter.

        deadline = time.monotonic() + 45
        time.sleep(2)
        while time.monotonic() < deadline:
            rows = vnc.ocr_read_vnc_region(host, port, password, languages=("en", "ko"))
            if homepage_visible(rows):
                print("Verified www.google.com and Google Search controls in the VNC browser.")
                return
            time.sleep(1)
        raise RuntimeError(
            "Google home was not confirmed. Inspect the VNC screen for a consent page, "
            "network error, or an unfocused browser. Do not bypass a challenge."
        )
    finally:
        vnc.disconnect_vnc()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default=os.getenv("RPA_VNC_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=os.getenv("RPA_VNC_PORT", "5900"))
    parser.add_argument("--speed", type=float, default=0.8)
    parser.add_argument("--scale", type=float, default=1.0)
    parser.add_argument("--ocr-retries", type=int)
    args = parser.parse_args()
    if not 0 < args.speed <= 10:
        parser.error("Use a speed greater than 0 and at most 10.")
    replay(recorder(), args.host, args.port, os.getenv("VNC_PASSWORD", ""), args.speed)
