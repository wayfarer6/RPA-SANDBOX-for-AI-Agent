"""GUI diagnostics must not fail when stdout uses a Windows legacy codec."""
import importlib.util
import io
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

spec = importlib.util.spec_from_file_location(
    "recorder_logging_test", Path(__file__).resolve().parents[1] / "sample-rpa/gui_recorder-v7.py")
recorder = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = recorder
spec.loader.exec_module(recorder)


class RecorderLogging(unittest.TestCase):
    def setUp(self):
        tk_patch = patch.object(recorder, "tk", Mock(NORMAL="normal", END="end", DISABLED="disabled"))
        tk_patch.start()
        self.addCleanup(tk_patch.stop)

    def test_gui_keeps_unicode_and_legacy_stdout_cannot_interrupt_save(self):
        gui = Mock()
        message = "Saved: C:/작업/고객😀/recording"
        raw = io.BytesIO()
        stream = io.TextIOWrapper(raw, encoding="cp949")
        with patch.object(sys, "stdout", stream):
            recorder.RecorderGUI.log_msg(gui, message)
        stream.flush()
        self.assertIn("Saved:", raw.getvalue().decode("cp949"))
        self.assertIn(message, gui.log.insert.call_args.args[1])

    def test_pythonw_without_stdout(self):
        with patch.object(sys, "stdout", None):
            recorder.RecorderGUI.log_msg(Mock(), "Saved")


if __name__ == "__main__":
    unittest.main()
