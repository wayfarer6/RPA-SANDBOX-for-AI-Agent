"""Run with the OCR dependencies installed: python tests/test_ocr_runtime.py."""
import importlib.util
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "integrations/rpa-mcp"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sample-rpa"))


class OCRFailureIsolation(unittest.TestCase):
    def test_shared_ocr_peer_closes_without_reply(self):
        import socket
        from ocr_service import SharedOCRError, request

        client, peer = socket.socketpair()
        with client, peer:
            # Half-close only the reply direction to reproduce EOF after the request is written.
            peer.shutdown(socket.SHUT_WR)
            with patch("ocr_service.endpoint"), patch("ocr_service._start_or_connect",
                                                        return_value=(client, "test-token")):
                with self.assertRaisesRegex(SharedOCRError, "exited before replying"):
                    request("check")

    def test_screen_capture_fallback_is_explicit_and_opt_in(self):
        import base64
        from authoring import screen_result
        from ocr_service import SharedOCRError

        frame = b"test-frame", 1920, 1080
        with patch("authoring.require_ocr", side_effect=SharedOCRError("closed")), \
                patch("authoring.engine.recognize") as recognize:
            result, png = screen_result(frame, {"ocr": True, "include_image": True})
            self.assertEqual((result["ocr_status"], result["verification"]), ("unavailable", "unverified"))
            self.assertNotIn("text", result)
            self.assertEqual(base64.b64decode(png), frame[0])
            with self.assertRaisesRegex(RuntimeError, "OCR is unavailable"):
                screen_result(frame, {"ocr": True})
            result, png = screen_result(frame, {"ocr": False, "include_image": True})
            self.assertNotIn("ocr_status", result)
            self.assertEqual(base64.b64decode(png), frame[0])
            recognize.assert_not_called()

    def test_screen_capture_ocr_inference_failure_preserves_image(self):
        from authoring import screen_result
        from ocr_service import SharedOCRError

        with patch("authoring.require_ocr", return_value="cpu"), \
                patch("authoring.engine.recognize", side_effect=SharedOCRError("closed")):
            result, image = screen_result((b"test-frame", 1920, 1080), {"include_image": True})
            self.assertEqual(result["verification"], "unverified")
            self.assertTrue(image)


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
