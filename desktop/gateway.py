"""Authenticated loopback bridge between desktop MCP clients and the existing shared worker."""
import hmac
import json
import os
import socket
import socketserver
import sys
import threading

from runtime import PROFILE, SERVER, read, settings, workspace_catalog
from pathlib import Path


def copy_socket(source, target):
    try:
        while data := source.recv(65536):
            target.sendall(data)
    except OSError:
        pass
    finally:
        try:
            target.shutdown(socket.SHUT_WR)
        except OSError:
            pass


class Client(socketserver.StreamRequestHandler):
    rbufsize = 0

    def handle(self):
        self.connection.settimeout(5)
        if not hmac.compare_digest(self.rfile.readline(66), self.server.key):
            return
        self.connection.settimeout(None)
        from shared_worker import endpoint, start_or_connect
        import server
        profile = read(PROFILE, {})
        env = dict(os.environ, RPA_WORKSPACES=json.dumps(workspace_catalog(profile)),
                   RPA_WORKSPACE=profile["workspace"], RPA_CLIENT_PYTHON=sys.executable,
                   RPA_SHARED_OCR="1", RPA_OCR_PYTHON=sys.executable)
        with start_or_connect(endpoint(scope="broker"), entrypoint=SERVER / "broker.py") as worker:
            worker.sendall(json.dumps({"version": server.VERSION, "env": env}).encode() + b"\n")
            if worker.recv(1) != b"R":
                return
            self.connection.sendall(b"R")
            threading.Thread(target=copy_socket, args=(self.connection, worker), daemon=True).start()
            copy_socket(worker, self.connection)


class Listener(socketserver.ThreadingTCPServer):
    allow_reuse_address = os.name == "posix"
    daemon_threads = True


def serve():
    profile = read(PROFILE, {})
    config = settings(Path(profile["workspace"]))
    with Listener(("127.0.0.1", profile.get("mcp_port", config["port"])), Client) as listener:
        listener.key = (profile["token"] + "\n").encode()
        print("READY", flush=True)
        # Closing the Welcome window or losing its process also closes the listener.
        threading.Thread(target=lambda: (sys.stdin.buffer.read(), listener.shutdown()), daemon=True).start()
        listener.serve_forever(poll_interval=0.1)


def stdio():
    profile = read(PROFILE, {})
    if not profile:
        raise ValueError("Choose a workspace and start the MCP server in Welcome.")
    port = profile.get("mcp_port", settings(Path(profile["workspace"]))["port"])
    with socket.create_connection(("127.0.0.1", port), timeout=15) as client:
        client.sendall((profile["token"] + "\n").encode())
        if client.recv(1) != b"R":
            raise ConnectionError("Check the MCP connection in the desktop app.")
        client.settimeout(None)

        def send():
            try:
                while data := os.read(sys.stdin.fileno(), 65536):
                    client.sendall(data)
            except OSError:
                pass
            finally:
                try:
                    client.shutdown(socket.SHUT_WR)
                except OSError:
                    pass
        threading.Thread(target=send, daemon=True).start()
        while data := client.recv(65536):
            sys.stdout.buffer.write(data)
            sys.stdout.buffer.flush()


if __name__ == "__main__":
    sys.path.insert(0, str(SERVER))
    serve()
