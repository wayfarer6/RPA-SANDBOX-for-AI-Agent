"""Open the RPA Sandbox recorder web UI for the AltoroJ coordinate login."""

import os
import sys
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [
    str(ROOT.parents[1] / path) for path in ("integrations/rpa-mcp", "sample-rpa")
]
from record import RecordingSession


def main():
    if not os.environ.get("RPA_VAR_ALTORO_PASSWORD"):
        raise SystemExit("Set RPA_VAR_ALTORO_PASSWORD to the lab customer's password.")
    os.environ["ALTORO_OPEN_DESKTOP"] = "1"
    os.environ.setdefault("ALTORO_CLICK_PAUSE", "4")
    os.environ.setdefault("VNC_PASSWORD", "secret")
    options = {
        "directory": str(ROOT),
        "host": os.environ.get("RPA_VNC_HOST", "127.0.0.1"),
        "port": int(os.environ.get("RPA_VNC_PORT", "5905")),
        "mode": "viewer",
    }
    session = RecordingSession(options)
    try:
        script = ROOT / "2026-11-28-18-55-01/2026-11-28-18-55-01.py"
        session.toolbar.web_select_script(str(script))
        webbrowser.open(session.url)
        print(
            "Click Replay in the recorder to run Sign in. Press Ctrl+C here to close the viewer.",
            flush=True,
        )
        session.stop.wait()
    except KeyboardInterrupt:
        pass
    finally:
        session.close()


if __name__ == "__main__":
    main()
