"""Validate the OCR backend selected for this platform."""

from contextlib import redirect_stdout
from functools import lru_cache
import os
import sys


@lru_cache(maxsize=1)
def require_ocr():
    from ocr_service import enabled, request
    if enabled():
        return request("check")
    if sys.platform == "darwin":
        from apple_vision import vision_info

        vision_info()
        return "apple-vision"
    if sys.platform == "win32":
        from python_environment import check_windows_runtime
        check_windows_runtime()
    os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    try:
        with redirect_stdout(sys.stderr):
            import paddle
            from paddleocr import PaddleOCR  # Import the engine used by the recorder.

            # OCR model setup can leave the shared worker in static graph mode.
            # Run the readiness tensor eagerly, restoring the caller's mode.
            with paddle.base.dygraph.guard(paddle.CPUPlace()):
                tensor = paddle.ones([1])
                if tensor.numpy().item() != 1:
                    raise RuntimeError("PaddlePaddle failed its tensor check.")
    except Exception as exc:
        raise RuntimeError(
            f"PaddleOCR could not start: {exc}. Run RPA Sandbox: Install OCR Packages "
            "in VS Code, or configure the MCP bundle with a Python environment containing "
            "paddleocr and a working paddlepaddle CPU or GPU build."
        ) from exc
    return "cpu"


if __name__ == "__main__":
    try:
        print(require_ocr())
    except RuntimeError as exc:
        print(exc, file=sys.stderr)
        sys.exit(1)
