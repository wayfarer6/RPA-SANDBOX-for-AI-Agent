"""Robot keywords for the container guide's English Firefox desktop."""

import importlib.util
import os
import sys
from pathlib import Path

recorder_dir = Path(__file__).resolve().parents[3] / "sample-rpa"
sys.path.insert(0, str(recorder_dir))  # The macOS OCR helper lives beside the recorder.
spec = importlib.util.spec_from_file_location("gui_recorder", recorder_dir / "gui_recorder-v7.py")
vnc = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = vnc
spec.loader.exec_module(vnc)


class VncDesktop:
    def connect_to_desktop(self):
        vnc.connect_vnc(
            os.environ.get("RPA_VNC_HOST", "127.0.0.1"),
            int(os.environ.get("RPA_VNC_PORT", "5903")),
            os.environ.get("VNC_PASSWORD", ""),
        )

    def disconnect_from_desktop(self):
        vnc.disconnect_vnc()

    def open_firefox_support_page(self):
        # Firefox must have focus in the guest before running this test.
        vnc.key_down(0xFFE3)  # Control
        try:
            vnc.key_press(ord("l"))
        finally:
            vnc.key_up(0xFFE3)
        vnc.type_text("about:support")
        vnc.key_press(0xFF0D)  # Enter

    def verify_support_heading(self):
        vnc.assert_ocr_text(
            "firefox_support_heading", expected="Troubleshooting Information",
            languages=("en",), timeout=12,
        )
