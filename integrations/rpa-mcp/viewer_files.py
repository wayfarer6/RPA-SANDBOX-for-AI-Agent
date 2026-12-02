"""Bounded file exchange with one running sandbox's mounted desktop home."""
from contextlib import ExitStack, contextmanager
import json
import os
import stat
import tempfile
import time
from unicodedata import category, normalize
from urllib.parse import unquote

from sandbox_runtime import GRAPHICS_MODES
from shared_worker import locked

NAME = "RPA Exchange"
MAX_FILE = 16 * 1024 * 1024
MAX_FILES = 64
MAX_BYTES = 64 * 1024 * 1024
CHUNK = 65536
TIMEOUT = 30


class Rejected(ValueError):
    def __init__(self, status, message):
        self.status = status
        super().__init__(message)


def filename(encoded):
    try:
        name = normalize("NFC", unquote(encoded, errors="strict"))
    except UnicodeError as exc:
        raise Rejected(400, "Invalid file name.") from exc
    if (not name or len(name.encode("utf-8")) > 180 or name.startswith(".") or name != name.strip()
            or not all(category(c)[0] in "LMN" or c in " -_.()" for c in name)):
        raise Rejected(400, "Invalid file name.")
    return name


@contextmanager
def exchange(workspace, *, create=False):
    """Walk trusted mount components without following links, including the guest folder."""
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    with ExitStack() as stack:
        def folder(part, parent=None):
            fd = os.open(part, flags, dir_fd=parent)
            stack.callback(os.close, fd)
            return fd

        base = folder(workspace)
        config = folder("config", base)
        fd = os.open("sandbox.json", os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=config)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size > CHUNK:
                raise Rejected(403, "Invalid sandbox state.")
            state = json.load(stream)
        if (state.get("status") != "running" or state.get("engine") not in ("docker", "podman")
                or state.get("mode") not in GRAPHICS_MODES):
            raise Rejected(403, "File exchange requires a running managed sandbox.")
        home = base
        for part in ("sandbox", "volumes", state["engine"], state["mode"], "home"):
            home = folder(part, home)
        if create:
            try:
                os.mkdir(NAME, 0o700, dir_fd=home)
            except FileExistsError:
                pass
        try:
            directory = folder(NAME, home)
        except FileNotFoundError:
            directory = None
        yield directory


def inventory(directory):
    files, byte_count, count = [], 0, 0
    if directory is None:
        return files, byte_count, count
    with os.scandir(directory) as entries:
        for index, entry in enumerate(entries):
            if index >= MAX_FILES:
                raise Rejected(409, "Exchange folder contains too many entries.")
            count += 1
            try:
                info = entry.stat(follow_symlinks=False)
            except FileNotFoundError:
                continue
            byte_count += info.st_size if stat.S_ISREG(info.st_mode) else 0
            try:
                valid = filename(entry.name.replace("%", "%25")) == entry.name
            except Rejected:
                valid = False
            if valid and stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size <= MAX_FILE:
                files.append({"name": entry.name, "size": info.st_size})
    return sorted(files, key=lambda f: f["name"].casefold()), byte_count, count


def list_files(workspace):
    with exchange(workspace) as directory:
        return inventory(directory)[0]


def download(workspace, name):
    with exchange(workspace) as directory:
        if directory is None:
            raise Rejected(404, "File not found.")
        fd = os.open(name, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=directory)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                raise Rejected(404, "File not found.")
            if info.st_size > MAX_FILE:
                raise Rejected(413, "File exceeds the transfer limit.")
            data = stream.read(MAX_FILE + 1)
            if len(data) > MAX_FILE:
                raise Rejected(413, "File exceeds the transfer limit.")
            return data


def upload(workspace, name, length, stream, finish):
    """Stage privately, then publish atomically without overwriting."""
    with tempfile.NamedTemporaryFile(dir=workspace / "config", prefix=".exchange-") as scratch:
        deadline = time.monotonic() + TIMEOUT
        remaining = length
        while remaining:
            if time.monotonic() >= deadline:
                raise Rejected(408, "Upload timed out.")
            block = stream.read1(min(remaining, CHUNK))
            if not block:
                raise Rejected(400, "Incomplete upload.")
            scratch.write(block)
            remaining -= len(block)
        scratch.flush()
        with locked(workspace / "config" / "sandbox-operation.lock"), finish():
            with exchange(workspace, create=True) as directory:
                _, total, count = inventory(directory)
                if total + length > MAX_BYTES or count >= MAX_FILES:
                    raise Rejected(409, "Exchange folder is full.")
                try:
                    os.link(scratch.name, name, dst_dir_fd=directory, follow_symlinks=False)
                except FileExistsError as exc:
                    raise Rejected(409, "A file with this name already exists.") from exc
