"""Give each Unix socket client its own RPA MCP stdio connection."""
import asyncio
import contextlib
import os
import pathlib
import stat
import sys

SOCKET = pathlib.Path("/ipc/rpa.sock")
MAX_CLIENTS = asyncio.Semaphore(4)


async def copy(reader, writer):
    try:
        while block := await reader.read(65536):
            writer.write(block)
            await writer.drain()
    finally:
        if writer.can_write_eof():
            with contextlib.suppress(OSError):
                writer.write_eof()


async def session(reader, writer):
    try:
        async with MAX_CLIENTS:
            command = [sys.executable, "/bundle/server/server.py"]
            process = await asyncio.create_subprocess_exec(
                *command, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE
            )
            tasks = [asyncio.create_task(copy(reader, process.stdin)),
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


async def main():
    os.umask(0o077)
    if SOCKET.exists():
        assert stat.S_ISSOCK(SOCKET.lstat().st_mode)
        SOCKET.unlink()
    async with await asyncio.start_unix_server(session, path=SOCKET, limit=65536) as server:
        await server.serve_forever()


asyncio.run(main())
