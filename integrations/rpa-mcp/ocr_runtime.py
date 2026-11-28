"""Validate the OCR backend selected for this platform."""

from contextlib import redirect_stdout
from functools import lru_cache
import os
import platform
import sys


@lru_cache(maxsize=1)
def require_ocr():
    if sys.platform == "darwin" and platform.machine().lower() in ("arm64", "aarch64"):
        try:
            with redirect_stdout(sys.stderr):
                from onnxruntime import get_available_providers
                from rapidocr import RapidOCR
                providers = get_available_providers()
        except Exception as exc:
            raise RuntimeError(
                f"RapidOCR could not start: {exc}. Run Install OCR Packages or install RapidOCR and ONNX Runtime."
            ) from exc
        device = "coreml" if "CoreMLExecutionProvider" in providers else "cpu"
        if os.environ.get("RPA_OCR_DEVICE", "").strip().lower() == "cpu":
            device = "cpu"
        return device
    os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    try:
        with redirect_stdout(sys.stderr):
            import paddle
            from paddleocr import PaddleOCR  # Import the engine used by the recorder.

            with paddle.device.device_guard("cpu"):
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
