"""Give each Unix socket client its own RPA MCP stdio connection."""
import argparse
import asyncio
import contextlib
import os
import pathlib
import stat
import sys
import threading

MAX_CLIENTS = asyncio.Semaphore(4)


async def copy(reader, writer, first=b""):
    try:
        if first:
            writer.write(first)
            await writer.drain()
        while block := await reader.read(65536):
            writer.write(block)
            await writer.drain()
    finally:
        if writer.can_write_eof():
            with contextlib.suppress(OSError):
                writer.write_eof()


async def session(reader, writer, server_script):
    try:
        async with MAX_CLIENTS:
            first = await reader.read(65536)
            if not first:
                return
            command = [sys.executable, str(server_script)]
            process = await asyncio.create_subprocess_exec(
                *command, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE
            )
            tasks = [asyncio.create_task(copy(reader, process.stdin, first)),
                     asyncio.create_task(copy(process.stdout, writer))]
            try:
                await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
                if tasks[0].done() and not tasks[1].done():
                    with contextlib.suppress(TimeoutError, OSError):
                        await asyncio.wait_for(asyncio.shield(tasks[1]), 3)
            finally:
                for task in tasks:
                    task.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)
                if process.returncode is None:
                    with contextlib.suppress(ProcessLookupError):
                        process.terminate()
                    try:
                        await asyncio.wait_for(process.wait(), 3)
                    except TimeoutError:
                        with contextlib.suppress(ProcessLookupError):
                            process.kill()
                        await process.wait()
    finally:
        writer.close()
        with contextlib.suppress(OSError):
            await writer.wait_closed()


async def main(socket_path, server_script):
    os.umask(0o077)
    try:
        mode = socket_path.lstat().st_mode
    except FileNotFoundError:
        pass
    else:
        if not stat.S_ISSOCK(mode):
            raise RuntimeError(f"Refusing to replace a non-socket path: {socket_path}")
        try:
            _, writer = await asyncio.open_unix_connection(socket_path)
        except ConnectionRefusedError:
            socket_path.unlink()
        else:
            writer.close()
            await writer.wait_closed()
            raise RuntimeError(f"An RPA MCP adapter is already listening at {socket_path}")
    viewer = None
    if os.environ.get("RPA_VIEWER_PORT"):
        sys.path.insert(0, str(server_script.resolve().parent))
        from isolated import Isolated
        from isolated_viewer import serve
        service = Isolated(os.environ, "viewer")
        viewer = serve(service.root, service.viewer_port)
        threading.Thread(target=viewer.serve_forever, daemon=True).start()
    async with await asyncio.start_unix_server(
        lambda reader, writer: session(reader, writer, server_script),
        path=socket_path, limit=65536, start_serving=False,
    ) as server:
        socket_path.chmod(0o600)
        try:
            await server.serve_forever()
        finally:
            if viewer:
                viewer.shutdown()
                viewer.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--socket", type=pathlib.Path, default=pathlib.Path("/ipc/rpa.sock"))
    parser.add_argument("--server", type=pathlib.Path, default=pathlib.Path("/bundle/server/server.py"))
    args = parser.parse_args()
    asyncio.run(main(args.socket, args.server))
