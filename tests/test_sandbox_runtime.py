"""Regression tests for loopback port discovery on Debian podman-compose."""
from pathlib import Path
from subprocess import CompletedProcess
import sys
import unittest
from unittest.mock import Mock, call, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "integrations/rpa-mcp"))
from sandbox_runtime import _vnc_binding


class VncBindingTests(unittest.TestCase):
    def binding(self, compose, docker=False):
        return _vnc_binding(compose, ["podman"], "test-project", "cpu", docker, {}, Path("runtime.log"))

    @patch("sandbox_runtime.subprocess.run")
    def test_debian_compose_uses_native_port_for_one_scoped_container(self, native):
        compose = Mock(return_value=CompletedProcess([], 1, ""))
        native.side_effect = [CompletedProcess([], 0, "abc123\n"),
                              CompletedProcess([], 0, "127.0.0.1:43210\n")]
        self.assertEqual(self.binding(compose), ("127.0.0.1", 43210))
        compose.assert_called_once_with(["port", "cpu", "5900"], output=True, check=False)
        self.assertEqual(native.call_args_list, [
            call(["podman", "ps", "--filter", "label=com.docker.compose.project=test-project",
                  "--filter", "label=com.docker.compose.service=cpu", "--quiet"],
                 env={}, capture_output=True, text=True, timeout=45, check=True),
            call(["podman", "port", "abc123", "5900/tcp"],
                 env={}, capture_output=True, text=True, timeout=45),
        ])

    @patch("sandbox_runtime.subprocess.run")
    def test_does_not_guess_a_container(self, native):
        for output in ("", "abc123\ndef456", "--all"):
            with self.subTest(output=output):
                native.reset_mock()
                native.return_value = CompletedProcess([], 0, output)
                compose = Mock(return_value=CompletedProcess([], 1, ""))
                with self.assertRaisesRegex(RuntimeError, "local VNC port|invalid container ID"):
                    self.binding(compose)
                self.assertEqual(native.call_count, 1)

    @patch("sandbox_runtime.subprocess.run")
    def test_non_loopback_native_mapping_is_rejected(self, native):
        compose = Mock(return_value=CompletedProcess([], 1, ""))
        native.side_effect = [CompletedProcess([], 0, "abc123"),
                              CompletedProcess([], 0, "0.0.0.0:43210\n")]
        with self.assertRaisesRegex(RuntimeError, "local VNC port"):
            self.binding(compose)

    def test_previous_compose_response_stays_supported(self):
        for docker, response in ((False, "43210"), (True, "127.0.0.1:43210")):
            with self.subTest(docker=docker):
                compose = Mock(return_value=CompletedProcess([], 0, response))
                self.assertEqual(self.binding(compose, docker), ("127.0.0.1", 43210))
                compose.assert_called_once_with(["port", "cpu", "5900"], output=True, check=docker)


if __name__ == "__main__":
    unittest.main()
