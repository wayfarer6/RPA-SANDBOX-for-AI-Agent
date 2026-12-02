"""Keep stale shared workers and brokers away from upgraded viewer modules."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "integrations/rpa-mcp"))
from shared_worker import endpoint


class WorkerFingerprintTest(unittest.TestCase):
    def test_viewer_dependency_changes_invalidate_worker_and_broker(self):
        variants = {}
        expected = ("isolated.py", "isolated_viewer.py", "viewer_files.py")

        def runtime_file(path):
            return variants.get(path.name, path.name).encode()

        with tempfile.TemporaryDirectory() as tmp, patch("shared_worker.tempfile.gettempdir", return_value=tmp), \
                patch.object(Path, "read_bytes", runtime_file):
            for scope in ("worker", "broker"):
                original = endpoint(scope, "/fixture")
                self.assertEqual(endpoint(scope, "/fixture"), original)
                for name in expected:
                    variants[name] = name + ":changed"
                    self.assertNotEqual(endpoint(scope, "/fixture"), original, (scope, name))
                    variants.clear()
                    self.assertEqual(endpoint(scope, "/fixture"), original)
