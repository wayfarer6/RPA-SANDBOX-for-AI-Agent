"""Host the established private MCP listener from the Electron app."""
import json
import os
from pathlib import Path
import sys

app_dir = Path(__file__).resolve().parent
sys.path.insert(0, str(app_dir if (app_dir / "http_connection.py").is_file() else app_dir.parent))
engine = Path(os.environ["RPA_ELECTRON_ENGINE"])
sys.path.insert(0, str(engine))
from http_connection import DesktopHTTP


def main():
    request = json.loads(sys.stdin.buffer.readline(16000))
    root = Path(request["isolatedRoot"])
    workspace = Path(request["workspace"])
    with __import__("contextlib").closing(DesktopHTTP(
        port=request["port"], remote_url=request["origin"], workspace=workspace,
        recordings=workspace, python=sys.executable, server=engine / "server.py",
        env={}, replay=request.get("replay") is True, isolated_root=root, isolated_engine="docker",
    )) as listener:
        print(json.dumps({"url": listener.url, "port": listener.port, "token": listener.token}), flush=True)
        # The parent owns lifetime; EOF on its pipe closes the loopback listener.
        sys.stdin.buffer.read(1)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print(json.dumps({"error": True}), flush=True)
        sys.exit(1)
