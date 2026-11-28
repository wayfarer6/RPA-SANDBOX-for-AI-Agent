"""Authenticate the remembered passkeys.eu demo account using KeePassXC over VNC."""

import argparse
import importlib
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "sample-rpa"))
vnc = sys.modules.get("gui_recorder") or importlib.import_module("gui_recorder-v7")


def replay(host, port, password, speed):
    def click(box, x_fraction=0.5, y_offset=0):
        left, top, right, bottom = box
        x = round(left + (right - left) * x_fraction)
        y = round((top + bottom) / 2 + y_offset)
        vnc.mouse_move(x, y)
        time.sleep(0.45 / speed)
        vnc.mouse_click(x, y)

    def shortcut(modifier, key):
        vnc.key_down(modifier)
        try:
            vnc.key_press(key)
        finally:
            vnc.key_up(modifier)

    vnc.connect_vnc(host, port, password)
    try:
        shortcut(0xFFE3, ord("l"))
        time.sleep(0.5)
        vnc.type_text("https://passkeys.eu/", delay=0.05)
        vnc.key_press(0xFF0D)
        time.sleep(2)
        completed = set()
        deadline = time.monotonic() + 75
        while time.monotonic() < deadline:
            rows = vnc.ocr_read_vnc_region(host, port, password, languages=("en",))

            def find(pattern, rows=rows):
                hits = [
                    r["xyxy"]
                    for r in rows
                    if re.search(pattern, r["text"], re.IGNORECASE)
                ]
                return hits[0] if len(hits) == 1 else None

            origin = any(
                r["xyxy"][1] < 125
                and re.fullmatch(
                    r"[^\w/]*passkeys\.eu/?", r["text"].strip(), re.IGNORECASE
                )
                for r in rows
            )
            if find(r"you.re logged in") and find(r"^log out$") and origin:
                if "authenticate" not in completed:
                    raise RuntimeError(
                        "Account already signed in. Log out before recording a new authentication."
                    )
                print("Verified KeePassXC authentication and signed-in page.")
                return

            action = target = None
            if find(r"^KeePassXC - Passkey credentials$") and find(
                r"^Relying Party:\s*passkeys\.eu$"
            ):
                action, target = "authenticate", find(r"^Authenticate$")
            elif find(r"^KeePassXC - Browser Access Request$") and find(
                r"^https://passkeys\.eu is requesting access to the following entries"
            ):
                if "entry" not in completed:
                    action, target = (
                        "entry",
                        find(r"^Corbado Passkeys Demo \(Passkey\)"),
                    )
                else:
                    action, target = "allow", find(r"^Allow Selected$")
            elif (
                "authenticate" in completed
                and find(r"^Passwords - KeePassXC$")
                and "focus" not in completed
            ):
                shortcut(0xFFE9, 0xFF09)
                completed.add("focus")
            elif origin:
                if find(r"^Login with Passkey$"):
                    action, target = "login", find(r"^Login with Passkey$")
                elif find(r"already have an account\?.*Log in"):
                    action = "switch"
                    target = find(r"already have an account\?.*Log in")
                elif find(r"^Log in$") and find(r"^Email address$"):
                    if find(r"Corbado Passkeys Demo.*KEEPASSXC-BROWSER PASSKEYS"):
                        action, target = (
                            "suggestion",
                            find(r"Corbado Passkeys Demo.*KEEPASSXC-BROWSER PASSKEYS"),
                        )
                    elif "suggestion" in completed:
                        action, target = "continue", find(r"^Continue$")
                    else:
                        action, target = "email", find(r"^Email address$")

            if target and action not in completed:
                click(
                    target,
                    0.91 if action == "switch" else 0.5,
                    32 if action == "email" else 0,
                )
                completed.add(action)
                print("Completed:", action, flush=True)
            time.sleep(0.45)
        raise RuntimeError(
            "Authentication incomplete. Inspect the recorder screen. Last steps: "
            + ", ".join(sorted(completed))
        )
    finally:
        vnc.disconnect_vnc()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default=os.getenv("RPA_VNC_HOST", "127.0.0.1"))
    parser.add_argument(
        "--port", type=int, default=int(os.getenv("RPA_VNC_PORT", "5900"))
    )
    parser.add_argument("--password", default=os.getenv("VNC_PASSWORD", ""))
    parser.add_argument("--speed", type=float, default=0.8)
    parser.add_argument("--scale", type=float, default=1.0)
    parser.add_argument("--ocr-retries", type=int)
    args = parser.parse_args()
    if not 0 < args.speed <= 10:
        parser.error("Use a speed greater than 0 and at most 10.")
    replay(args.host, args.port, args.password, args.speed)
