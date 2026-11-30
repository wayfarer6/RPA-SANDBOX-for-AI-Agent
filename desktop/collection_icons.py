"""Constrain user-selected and imported collection images to a static PNG."""
from base64 import b64decode, b64encode
from binascii import Error as Base64Error
import io
import os
from pathlib import Path
import stat
import subprocess
import sys

if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    package = here / "server"
    sys.path.insert(0, str(package if package.is_dir() else here.parent / "integrations/rpa-mcp"))

from collection_store import MAX_COLLECTION_ICON_BYTES

MAX_SOURCE_SIZE = 4 * 1024 * 1024
MAX_DIMENSION = 2048
ICON_SIZE = 64


def normalize(data, *, png_only=False, interpreter=None):
    try:
        from PIL import Image, ImageOps
    except ImportError as exc:
        # Welcome may run outside the Python environment it installed for the
        # workspace. Decode with that interpreter, not an imported site path.
        if interpreter and Path(interpreter).is_file():
            try:
                result = subprocess.run([str(interpreter), str(Path(__file__).resolve()),
                                         "png" if png_only else "image"], input=data,
                                        capture_output=True, timeout=15)
            except (OSError, subprocess.TimeoutExpired) as error:
                raise ValueError("The workspace Python could not read this image.") from error
            if result.returncode:
                raise ValueError(result.stderr.decode("utf-8", errors="replace").strip()[:240]
                                 or "The workspace Python could not read this image.")
            if (not result.stdout.startswith(b"\x89PNG\r\n\x1a\n")
                    or len(result.stdout) > MAX_COLLECTION_ICON_BYTES):
                raise ValueError("The workspace Python did not return a valid icon.")
            return result.stdout
        raise ValueError("Set up the Python environment to import a custom icon.") from exc
    try:
        with Image.open(io.BytesIO(data), formats=("PNG",) if png_only else ("PNG", "JPEG", "GIF")) as source:
            if max(source.size) > MAX_DIMENSION:
                raise ValueError("Choose an image no larger than 2048 × 2048 pixels.")
            # The first frame is intentional: previews and export never animate.
            image = ImageOps.exif_transpose(source).convert("RGBA")
            image.thumbnail((ICON_SIZE, ICON_SIZE), Image.Resampling.LANCZOS)
            canvas = Image.new("RGBA", (ICON_SIZE, ICON_SIZE))
            canvas.alpha_composite(image, ((ICON_SIZE - image.width) // 2, (ICON_SIZE - image.height) // 2))
            output = io.BytesIO()
            canvas.save(output, format="PNG")
    except (OSError, Image.DecompressionBombError) as exc:
        raise ValueError("Choose a readable PNG, JPEG, or GIF image.") from exc
    return output.getvalue()


def from_file(path, *, interpreter=None):
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_SOURCE_SIZE:
            raise ValueError("Choose a normal image file no larger than 4 MiB.")
        data = stream.read(MAX_SOURCE_SIZE + 1)
    if len(data) > MAX_SOURCE_SIZE:
        raise ValueError("Choose an image file no larger than 4 MiB.")
    return normalize(data, interpreter=interpreter)


def from_manifest(value, *, interpreter=None):
    if not isinstance(value, str) or len(value) > 4 * ((MAX_COLLECTION_ICON_BYTES + 2) // 3):
        raise ValueError("The collection icon is not a valid portable PNG.")
    try:
        data = b64decode(value, validate=True)
    except Base64Error as exc:
        raise ValueError("The collection icon is not a valid portable PNG.") from exc
    if not 0 < len(data) <= MAX_COLLECTION_ICON_BYTES:
        raise ValueError("The collection icon is not a valid portable PNG.")
    return normalize(data, png_only=True, interpreter=interpreter)


def portable(png):
    return b64encode(png).decode("ascii")


if __name__ == "__main__":
    try:
        raw = sys.stdin.buffer.read(MAX_SOURCE_SIZE + 1)
        if len(raw) > MAX_SOURCE_SIZE:
            raise ValueError("Choose an image file no larger than 4 MiB.")
        sys.stdout.buffer.write(normalize(raw, png_only=sys.argv[1:] == ["png"]))
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
