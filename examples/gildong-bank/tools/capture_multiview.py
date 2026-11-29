"""Record the real RPA Sandbox Multi-View (optional: pip install playwright).

Run from any directory. Stop with Ctrl+C; the browser context must close to
finalize its WebM. This viewer sends no keyboard or pointer input to either VM.
"""
import argparse
import asyncio
import json
from pathlib import Path
import sys
import time

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / 'integrations/rpa-mcp'))
from multiview import MultiViewServer
from vnc_profile import load_password


async def capture(args):
    from playwright.async_api import async_playwright
    output = Path(args.output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    viewer = MultiViewServer([
        {'id': 'rpa-bank', 'name': 'Agent 1 · RPA Bank · VNC 5901', 'host': args.host, 'port': 5901, 'password': load_password(args.host, 5901)},
        {'id': 'gildong-bank', 'name': 'Agent 2 · Gildong Bank · VNC 5900', 'host': args.host, 'port': 5900, 'password': load_password(args.host, 5900)},
    ])
    viewer.start()
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(viewport={'width':1920,'height':1080},
                record_video_dir=str(output), record_video_size={'width':1920,'height':1080})
            page = await context.new_page()
            await page.goto(viewer.browser_url())
            started = time.time()
            (output / 'capture.json').write_text(json.dumps({'started': started, 'size':[1920,1080]}))
            print('Multi-View capture started. Stop via stop file or Ctrl+C.', flush=True)
            try:
                while not (output / 'stop').exists():
                    command_path = output / 'command.json'
                    if command_path.exists():
                        command = json.loads(command_path.read_text())
                        command_path.unlink()
                        if command.get('screenshot'):
                            await page.screenshot(path=str(output / command['screenshot']))
                        if command.get('focus') is not None:
                            if command['focus'] == 'grid':
                                if await page.locator('#back').is_visible():
                                    await page.locator('#back').click()
                            else:
                                await page.locator('.tile').nth(int(command['focus'])).locator('.focus').click()
                    await asyncio.sleep(.3)
            finally:
                await context.close()
                await browser.close()
    finally:
        viewer.stop()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--output', required=True)
    asyncio.run(capture(parser.parse_args()))
