"""Run native macOS Vision OCR, including from a translated Python process."""

from functools import lru_cache
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

SOURCE = Path(__file__).with_suffix(".swift")


def _run(command, timeout):
    try:
        return subprocess.run(command, capture_output=True, text=True, check=True, timeout=timeout).stdout
    except (OSError, subprocess.SubprocessError) as exc:
        detail = (getattr(exc, "stderr", None) or str(exc)).strip()
        raise RuntimeError(detail or "Apple Vision OCR failed.") from exc


@lru_cache(maxsize=1)
def _helper():
    if sys.platform != "darwin":
        raise RuntimeError("Apple Vision OCR runs on macOS.")
    native_arm = platform.machine() == "arm64"
    if not native_arm:
        for key in ("sysctl.proc_translated", "hw.optional.arm64"):
            try:
                native_arm = _run(["/usr/sbin/sysctl", "-n", key], 5).strip() == "1"
            except RuntimeError:
                continue
            if native_arm:
                break
    arch = "arm64" if native_arm else "x86_64"
    key = sha256(SOURCE.read_bytes() + arch.encode()).hexdigest()[:16]
    cache = Path(os.environ.get("RPA_VISION_CACHE") or (Path.home() / "Library" / "Caches" / "RPA Sandbox" / "Vision"))
    cache.mkdir(parents=True, exist_ok=True)
    binary = cache / f"vision-{arch}-{key}"
    if not binary.is_file():
        with TemporaryDirectory(dir=cache) as work:
            candidate = Path(work) / "vision"
            try:
                _run([
                    "/usr/bin/arch", f"-{arch}", "/usr/bin/xcrun", "swiftc", "-O",
                    "-target", f"{arch}-apple-macos13.0", str(SOURCE), "-o", str(candidate),
                ], 120)
            except RuntimeError as exc:
                raise RuntimeError(f"Apple Vision requires macOS 13+ and Xcode Command Line Tools: {exc}") from exc
            os.replace(candidate, binary)
    return (str(binary),), arch


def _invoke(*arguments):
    command, arch = _helper()
    response = json.loads(_run([*command, *arguments], 60))
    if response.get("architecture") != arch:
        raise RuntimeError("Apple Vision OCR did not start with the expected native architecture.")
    return response


@lru_cache(maxsize=1)
def vision_info():
    return _invoke("--info")


def recognize_vision(image, languages, min_confidence):
    if not isinstance(image, (str, os.PathLike)):
        from PIL import Image

        with TemporaryDirectory() as work:
            filename = Path(work) / "capture.png"
            pixels = image[..., ::-1] if image.ndim == 3 and image.shape[-1] == 3 else image
            Image.fromarray(pixels).save(filename)
            return recognize_vision(filename, languages, min_confidence)
    lines = _invoke(os.fspath(image), *languages)["lines"]
    return [line for line in lines if line["confidence"] >= min_confidence]
