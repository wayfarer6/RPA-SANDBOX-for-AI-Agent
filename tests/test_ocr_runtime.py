"""Run with the OCR dependencies installed: python tests/test_ocr_runtime.py."""
import importlib.util
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "integrations/rpa-mcp"))


@unittest.skipUnless(sys.platform != "darwin" and importlib.util.find_spec("paddle") and importlib.util.find_spec("paddleocr"),
                     "PaddlePaddle and PaddleOCR are required")
class OCRReadiness(unittest.TestCase):
    def test_readiness_in_static_and_dynamic_mode_preserves_mode(self):
        import paddle
        from ocr_runtime import require_ocr

        original_dynamic = paddle.in_dynamic_mode()
        try:
            with patch.dict(os.environ, {"RPA_SHARED_OCR": "0"}):
                for dynamic in (False, True):
                    with self.subTest(dynamic=dynamic):
                        (paddle.disable_static if dynamic else paddle.enable_static)()
                        require_ocr.cache_clear()
                        self.assertEqual(require_ocr(), "cpu")
                        self.assertEqual(paddle.in_dynamic_mode(), dynamic)
        finally:
            require_ocr.cache_clear()
            (paddle.disable_static if original_dynamic else paddle.enable_static)()


if __name__ == "__main__":
    unittest.main()
