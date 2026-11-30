#!/usr/bin/env python3
"""Record a public DuckDuckGo search using only RPA Sandbox VNC and OCR."""
import argparse
import json
import os
from pathlib import Path
from queue import Empty, Queue
import re
import subprocess
import sys
from threading import Thread
from time import monotonic, sleep

HOME = "https://duckduckgo.com/"
CTRL, ENTER = 0xFFE3, 0xFF0D
WIDTH, HEIGHT = 1920, 1080
HINTS = {"search", "search the web", "search duckduckgo",
         "search with duckduckgo", "search without being tracked",
         "search the web without being tracked"}
BLOCKS = ("captcha", "unusual traffic", "verify you are human",
          "verify that you are human", "prove you are human", "are you a robot", "not a robot",
          "select all squares containing", "complete the following challenge",
          "access denied", "this site cant be reached", "you are not connected",
          "before you continue to duckduckgo")


class MCP:
    def __init__(self, entry, out, host, port):
        self.entry, self.out, self.host, self.port = entry, out, host, port
        self.pending, self.seq = Queue(), 0

    def __enter__(self):
        env = dict(os.environ, RPA_WORKSPACE=str(self.out),
                   RPA_RECORDINGS_DIR=str(self.out / "recordings"),
                   RPA_VNC_HOST=self.host, RPA_VNC_PORT=str(self.port))
        self.process = subprocess.Popen([sys.executable, str(self.entry)], env=env,
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        text=True, encoding="utf-8")
        Thread(target=self._listen, daemon=True).start()
        try:
            self.request("initialize", {"protocolVersion": "2025-11-25", "capabilities": {},
                                        "clientInfo": {"name": "duckduckgo-gui-demo", "version": "1"}})
            self.request("notifications/initialized", {}, notification=True)
        except BaseException:
            self.__exit__()
            raise
        return self

    def __exit__(self, *_):
        self.process.stdin.close()
        try:
            self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
        self.process.stdout.close()

    def _listen(self):
        try:
            for line in self.process.stdout:
                self.pending.put(line)
        finally:
            self.pending.put(None)

    def request(self, method, params, notification=False):
        data = dict(jsonrpc="2.0", method=method, params=params)
        if not notification:
            self.seq += 1
            data["id"] = self.seq
        self.process.stdin.write(json.dumps(data) + "\n")
        self.process.stdin.flush()
        if notification:
            return None
        end = monotonic() + 90
        while monotonic() < end:
            try:
                line = self.pending.get(timeout=max(0, end - monotonic()))
            except Empty:
                break
            if line is None:
                raise RuntimeError("RPA Sandbox MCP server exited.")
            msg = json.loads(line)
            if msg.get("id") == self.seq:
                if "error" in msg:
                    raise RuntimeError(f"{method}: {msg['error']}")
                return msg["result"]
        raise TimeoutError(f"MCP timeout: {method}")

    def call(self, tool, **kwargs):
        result = self.request("tools/call", {"name": tool, "arguments": kwargs})
        payload = [b["text"] for b in result["content"] if b["type"] == "text"]
        if result.get("isError") or not payload:
            raise RuntimeError(f"{tool}: {' '.join(payload)}")
        return json.loads(payload[0])


def words(text):
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def contains(haystack, needle):
    return f" {words(needle)} " in f" {words(haystack)} "


def visible(frame):
    x0, y0, cw, ch = frame["bbox"]
    for line in frame["lines"]:
        xy = line.get("xyxy", ())
        if len(xy) != 4 or line.get("confidence", 0) < .65:
            continue
        a, b, c, d = xy
        if 0 <= a < c <= cw and 0 <= b < d <= ch:
            yield line["text"], (x0+a, y0+b, x0+c, y0+d)


class Desktop:
    def __init__(self, mcp, session):
        self.mcp, self.session = mcp, session

    def call(self, method, **opts):
        return self.mcp.call("rpa_record_" + method, session_id=self.session, **opts)

    def key(self, *keys):
        self.call("input", action="key", keys=list(keys))

    def text(self, text):
        self.call("input", action="text", text=text)

    def click(self, x, y):
        self.call("input", action="click", x=x, y=y, button=1)

    def screen(self):
        frame = self.call("screen", languages=["en"])
        if (frame["width"], frame["height"]) != (WIDTH, HEIGHT):
            raise RuntimeError("The dedicated desktop must be 1920x1080 and use 100% zoom.")
        return frame

    def checkpoint(self, frame, hit, label, expected=None):
        text, (x1, y1, x2, y2) = hit
        x, y = max(x1-5, 0), max(y1-5, 0)
        self.call("save_region", frame_id=frame["frame_id"], kind="ocr",
                  bbox=[x, y, min(WIDTH, x2+5)-x, min(HEIGHT, y2+5)-y],
                  name=label, expected_text=expected or text, languages=["en"])


def browser_address(rows):
    return any(y2 <= 150 and re.match(r"^(?:https?://)?(?:www\.)?duckduckgo\.com(?:[/?#\s]|$)",
                                      text.strip().lower())
               for text, (_, _, _, y2) in rows)


def stop_if_blocked(rows):
    for text, (_, y, _, _) in rows:
        if 85 <= y <= 900 and any(contains(text.replace("'", ""), phrase) for phrase in BLOCKS):
            raise RuntimeError("An interstitial, CAPTCHA or browser error was detected. Stopped without further input.")


def search_box(rows):
    hits = [(text, box) for text, box in rows
            if words(text) in HINTS and 320 <= box[1] <= 710
            and 500 <= (box[0]+box[2])/2 <= 1420]
    if len(hits) != 1:
        return None
    _, (x1, y1, x2, y2) = hits[0]
    return ((x1+x2)//2, (y1+y2)//2)


def wait_screen(d, rule, explanation, timeout=20):
    deadline = monotonic() + timeout
    while True:
        frame = d.screen()
        rows = list(visible(frame))
        stop_if_blocked(rows)
        hit = rule(rows)
        if hit is not None:
            return frame, hit
        if monotonic() >= deadline:
            raise RuntimeError(explanation)
        sleep(.45)


def search(d, query, domain, manual_box=None, timeout=20):
    d.screen()  # Validate resolution before sending any keys.
    d.key(CTRL, ord("l"))
    d.text(HOME)
    d.key(ENTER)

    def input_location(rows):
        if not browser_address(rows):
            return None
        auto = search_box(rows)
        if auto is not None:
            return auto
        # Optional manual calibration for a blank search field. This fallback
        # is allowed only if the central homepage wordmark is recognized.
        if manual_box and any(words(text) == "duckduckgo" and 240 <= box[1] <= 640
                              and 500 <= (box[0]+box[2])/2 <= 1420 for text, box in rows):
            return manual_box
        return None

    _, point = wait_screen(d, input_location,
        "The DuckDuckGo homepage/search field was not recognized; no query was typed.", timeout)
    d.click(*point)
    d.text(query)
    d.key(ENTER)

    def results(rows):
        if not browser_address(rows):
            return None
        typed = next((row for row in rows if 95 <= row[1][1] <= 240
                      and words(row[0]) == words(query)), None)
        expected = next((row for row in rows if row[1][1] >= 170 and
                         re.search(r"(?<![a-z0-9.-])(?:www\.)?" + re.escape(domain)
                                   + r"(?:[\s/›»>]|$)", row[0].lower())), None)
        return (typed, expected) if typed and expected else None

    frame, (typed, expected) = wait_screen(d, results,
        "Search result was not verified: the visible query and expected result domain must both appear.", timeout)
    d.checkpoint(frame, typed, "search-query", query)
    # Checkpoint one changes the recorder event count. Re-read before checkpoint two.
    frame, (_, expected) = wait_screen(d, results, "Result disappeared before checkpoint.", timeout)
    d.checkpoint(frame, expected, "expected-result-domain", domain)


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mcpb-dir", required=True, type=Path, help="Unpacked RPA Sandbox MCPB")
    p.add_argument("--out", type=Path, default=Path("duckduckgo-demo"))
    p.add_argument("--host", choices=("127.0.0.1", "localhost", "::1"), default="127.0.0.1")
    p.add_argument("--port", type=int, default=5900)
    p.add_argument("--query", default="LibreOffice Writer")
    p.add_argument("--expect-domain", default="libreoffice.org")
    p.add_argument("--search-box", nargs=2, type=int, metavar=("X", "Y"),
                   help="Optional fallback: measured center of the blank homepage field")
    p.add_argument("--check-tools", action="store_true", help="Check real MCP schema without connecting to VNC")
    return p


def main():
    p = parser()
    args = p.parse_args()
    entry = (args.mcpb_dir / "server/server.py").resolve()
    if not entry.is_file():
        p.error("The unpacked bundle must contain server/server.py.")
    if not 1 <= args.port <= 65535:
        p.error("Use a valid VNC port.")
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9 -]{1,79}", args.query):
        p.error("Use a short, public ASCII demo query; not a secret or personal data.")
    domain = args.expect_domain.lower()
    if not re.fullmatch(r"(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,}", domain):
        p.error("Use a domain without scheme or path.")
    if args.search_box and not (500 <= args.search_box[0] <= 1420 and 320 <= args.search_box[1] <= 710):
        p.error("The fallback click must be in the central homepage search band.")
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out / "recordings").mkdir(exist_ok=True)
    with MCP(entry, out, args.host, args.port) as mcp:
        required = {"rpa_record_" + name for name in ("start", "screen", "input", "save_region", "stop")}
        offered = {t["name"] for t in mcp.request("tools/list", {})["tools"]}
        if required - offered:
            raise RuntimeError(f"Missing MCP tools: {', '.join(sorted(required - offered))}")
        if args.check_tools:
            print("RPA Sandbox MCP stdio initialized; all five recording tools available.")
            return
        session = mcp.call("rpa_record_start", browser=False, title="DuckDuckGo GUI search",
                           description="MCP-based: RPA Sandbox MCP (VNC + OCR). Search and verify DuckDuckGo results.",
                           target_app="DuckDuckGo in a desktop browser",
                           preconditions="Disposable English browser profile, maximized on 1920x1080 at 100%")
        d = Desktop(mcp, session["session_id"])
        try:
            search(d, args.query, domain, args.search_box)
        except BaseException:
            print("Search not verified. Any exported workflow is diagnostic only.", file=sys.stderr)
            try:
                d.call("stop")
            except Exception as exc:
                print(f"Could not finalize diagnostic recording: {exc}", file=sys.stderr)
            raise
        export = d.call("stop")
        if not (export.get("workflow") and export.get("events", 0) > 0 and export.get("path")):
            raise RuntimeError("Search verified, but RPA Sandbox did not confirm an export.")
        print(json.dumps({"status": "verified", "query": args.query, "domain": domain, "export": export},
                         ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError, ValueError, TimeoutError) as exc:
        raise SystemExit(str(exc))
