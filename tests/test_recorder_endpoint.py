"""Private endpoint handoff between the desktop launcher and its recorder."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock
from test_recorder_logging import recorder


class RecorderEndpoint(unittest.TestCase):
    def test_private_atomic_handoff_and_owned_cleanup(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "config" / "recorder-endpoint.json"
            gui = Mock(base_dir=folder)
            gui.var_host.get.return_value = "127.0.0.1"
            gui.var_port.get.return_value = "5901"
            gui.web_server.browser_url.return_value = "http://127.0.0.1:6081/session/private"
            gui.web_server.control_url.return_value = "http://127.0.0.1:6081/control/private"
            recorder._write_desktop_endpoint(path, gui)
            data = json.loads(path.read_text())
            self.assertEqual(data["pid"], os.getpid())
            self.assertEqual(data["port"], 5901)
            self.assertNotIn("password", data)
            if os.name != "nt":
                self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(list(path.parent.iterdir()), [path])
            data["pid"] += 1
            path.write_text(json.dumps(data))
            recorder._remove_desktop_endpoint(path)
            self.assertTrue(path.exists(), "Do not remove another recorder's descriptor")
            recorder._write_desktop_endpoint(path, gui)
            recorder._remove_desktop_endpoint(path)
            self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
