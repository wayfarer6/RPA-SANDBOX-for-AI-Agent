"""Development integration check for the packaged headless recorder, using only localhost."""
import http.client
import importlib.util
import json
import os
from pathlib import Path
import queue
import socket
import struct
import subprocess
import sys
import tempfile
import threading
from urllib.parse import urlsplit


def receive(stream, size):
    data = b""
    while len(data) < size:
        part = stream.recv(size - len(data))
        if not part:
            raise RuntimeError("Local smoke-test VNC endpoint closed unexpectedly")
        data += part
    return data


def fake_vnc(listener, received):
    try:
        with listener.accept()[0] as stream:
            stream.settimeout(10)
            stream.sendall(b"RFB 003.008\n")
            assert receive(stream, 12) == b"RFB 003.008\n"
            stream.sendall(b"\x01\x01")
            assert receive(stream, 1) == b"\x01"
            stream.sendall(b"\x00" * 4)
            receive(stream, 1)  # ClientInit, shared flag
            name = b"RPA local fixture"
            stream.sendall(struct.pack("!HHBBBBHHHBBB3xI", 80, 60, 32, 24, 0, 1, 255, 255, 255, 16, 8, 0, len(name)) + name)
            received.put(receive(stream, 16))
    except BaseException as exc:
        received.put(exc)


def browser_endpoint(url):
    target = urlsplit(url)
    assert target.scheme == "http" and target.hostname == "127.0.0.1"
    conn = http.client.HTTPConnection(target.hostname, target.port, timeout=10)
    try:
        conn.request("GET", "/api/scripts")
        response = conn.getresponse()
        assert response.status in (401, 403)
        response.read()
        conn.request("GET", target.path)
        response = conn.getresponse()
        assert response.status in (302, 303)
        cookie = response.getheader("Set-Cookie").split(";", 1)[0]
        response.read()
        conn.request("GET", "/", headers={"Cookie": cookie})
        response = conn.getresponse()
        assert response.status == 200 and b"noVNC" in response.read()
    finally:
        conn.close()


def smoke(resources):
    assert Path(sys.prefix).resolve() == (resources / "python").resolve(), "Run with the staged interpreter"
    assert importlib.util.find_spec("tkinter") is None, "Stage with --without-tk"
    config = json.loads((resources / "runtime.json").read_text(encoding="utf-8"))
    assert config["packages"]["novnc"] and config["packages"]["websockify"], "Stage the noVNC and websockify wheels first"
    with tempfile.TemporaryDirectory(prefix="rpa-electron-") as temp, socket.socket() as listener:
        home = Path(temp).resolve()
        recordings = home / "recordings"
        recordings.mkdir()
        absolute_python = resources / config["executable"]
        env = {key: os.environ[key] for key in ("SystemRoot", "WINDIR", "COMSPEC") if key in os.environ}
        env.update({"PATH": temp, "HOME": temp, "USERPROFILE": temp, "TMPDIR": temp, "TMP": temp, "TEMP": temp})
        if config.get("visionCache"):
            env["RPA_VISION_CACHE"] = str(resources / config["visionCache"])
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        listener.settimeout(16)
        received = queue.Queue()
        threading.Thread(target=fake_vnc, args=(listener, received), daemon=True).start()
        ready = queue.Queue()
        with (home / "stderr").open("w+", encoding="utf-8") as stderr:
            with subprocess.Popen([absolute_python, "-E", "-s", "-B", resources / config["recordEntry"]], cwd=home,
                                  env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=stderr,
                                  text=True, encoding="utf-8") as child:
                try:
                    child.stdin.write(json.dumps({"directory": str(recordings), "host": "127.0.0.1",
                                                  "port": listener.getsockname()[1], "mode": "record",
                                                  "ocr_optional": config["platform"] != "darwin" and not config["packages"]["paddle"],
                                                  "metadata": {"title": "Local smoke test"}}) + "\n")
                    child.stdin.flush()
                    threading.Thread(target=lambda: ready.put(child.stdout.readline()), daemon=True).start()
                    started = json.loads(ready.get(timeout=25))
                    if started.get("event") != "started":
                        raise RuntimeError(started.get("message", "Headless recorder did not start"))
                    browser_endpoint(started["url"])
                    with socket.create_connection(("127.0.0.1", started["port"]), timeout=10) as client:
                        assert receive(client, 12) == b"RFB 003.008\n"
                        client.sendall(b"RFB 003.008\n")
                        assert receive(client, 2) == b"\x01\x01"
                        client.sendall(b"\x01")
                        assert receive(client, 4) == b"\x00" * 4
                        client.sendall(b"\x01")
                        length, = struct.unpack("!I", receive(client, 24)[-4:])
                        assert receive(client, length) == b"RPA local fixture"
                        keys = struct.pack("!BB2xI", 4, 1, 97) + struct.pack("!BB2xI", 4, 0, 97)
                        client.sendall(keys)
                        actual = received.get(timeout=10)
                        if isinstance(actual, BaseException):
                            raise actual
                        assert actual == keys
                    stdout, _ = child.communicate(input="\n", timeout=15)
                    assert child.returncode == 0
                    events = [json.loads(line) for line in stdout.splitlines() if line.startswith("{")]
                    saved = next((event for event in events if event.get("event") == "saved"), None)
                    assert saved and saved["events"] >= 2, events
                    workflow = Path(saved["path"])
                    assert workflow.is_relative_to(recordings) and workflow.is_file()
                    print(f"Bundled CPython {config['version']} ({config['arch']}), no Tk/PATH Python: "
                          f"protected noVNC page (HTTP 200), local VNC key capture ({saved['events']} events) and recording export passed.")
                except BaseException:
                    child.kill()
                    raise


if __name__ == "__main__":
    smoke(Path(sys.argv[1]).resolve())
