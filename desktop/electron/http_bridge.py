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
    root = Path(request["isolatedRoot"]) if os.name != "nt" else None
    endpoint = request.get("desktop") or {}
    env = {"RPA_VNC_HOST": endpoint["host"], "RPA_VNC_PORT": str(endpoint["port"]),
           "VNC_PASSWORD": endpoint.get("password", "")} if endpoint else {}
    workspace = Path(request["workspace"])
    with __import__("contextlib").closing(DesktopHTTP(
        port=request["port"], remote_url=request["origin"], workspace=workspace,
        recordings=workspace, python=sys.executable, server=engine / "server.py",
        env=env, replay=request.get("replay") is True, isolated_root=root, isolated_engine="docker",
    )) as listener:
        if os.name == "nt":
            listener.check()  # Bind is not enough: require a working MCP session.
        print(json.dumps({"url": listener.url, "port": listener.port, "token": listener.token}), flush=True)
        # The parent owns lifetime; EOF on its pipe closes the loopback listener.
        sys.stdin.buffer.read(1)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        if os.environ.get("RPA_ELECTRON_HTTP_TEST_DIAGNOSTICS") == "1":
            import traceback
            locations = " > ".join(f"{Path(frame.filename).name}:{frame.lineno} ({frame.name})"
                                   for frame in traceback.extract_tb(error.__traceback__))
            print(f"HTTP smoke startup failed: {type(error).__name__}; errno={getattr(error, 'errno', None)};"
                  f" winerror={getattr(error, 'winerror', None)}; {locations}", file=sys.stderr, flush=True)
        print(json.dumps({"error": True}), flush=True)
        sys.exit(1)
