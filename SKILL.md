---
name: rpa-sandbox
description: >-
  Open the web recorder for a manual demonstration, or replay a GUI workflow that was already recorded with RPA-Sandbox instead of driving the screen step by step, and recover when the replay stops. Use when the target is a desktop or web app reached over VNC and a timestamped folder under sample-rpa holds a recorded Python macro: run it headlessly, read the exit code, and on exit 3 continue from the failed OCR check with computer use, or pause for a human on a virtual keyboard or captcha.
---

# RPA Sandbox: replay a saved macro first

## When the user wants to demonstrate a workflow

“I’ll make it myself”, “내가 만들게”, “내가 만들께” or “직접 보여줄게” means open the recorder now in an RPA conversation. Do not ask the user to find the menu or write a script. Explain briefly in their language. “웹 레코더 안에서 웹페이지나 프로그램의 버튼을 누르고 입력하는 과정을 보여 주세요. RPA가 순서를 저장해 다음에 그대로 따라 합니다. 비밀번호는 일반 입력으로 녹화하지 마세요.”

On the selected personal desktop, call `rpa_record_start` with `{"open_browser":true}` once. Keep the session alive. The browser opens on the MCP host. If launch fails, open the returned private URL on that host with an authorized browser tool. Never paste its session token in chat or logs. If the desktop is offline, help start the selected workspace first. For private sandboxes use the operator Studio with Take Control and Start Recording. Never bypass ownership. Leave input to the human. On “done”, stop the same session if still active, inspect the saved steps and ask before replay.



A recorded macro reproduces a fixed GUI workflow step by step over VNC. Replaying it costs no
vision or reasoning tokens and finishes in seconds; driving the same flow by looking at the screen
costs both, every run. So the order is always: **replay first, look at the screen only where the
replay hands over.**

You need: a terminal, Python 3, network reach to the VNC target (`host:port`, usually
`127.0.0.1:5900`), and the repository containing `sample-rpa/`.

## 1. Find the macro and what it needs

```bash
ls sample-rpa/*/meta.json            # one folder per recorded workflow
python3 -c "import json;d=json.load(open('sample-rpa/<timestamp>/meta.json'));m=d['cua_manifest'];print('resolution',d['resolution']);print('vars',[c['var'] for c in d.get('credentials') or []]);print('ocr',[r['name'] for r in d.get('ocr_regions') or []]);print('vkbd',[r['name'] for r in d.get('virtual_keyboards') or []])"
```

Pick the folder whose name/step list matches the task. Note three things:

- **Credential variable names** — the replay needs a value for each, or it stops with
  `ValueError`.
- **OCR regions** — a region check that fails ends the run with exit `3` and a handover payload.
- **Virtual keyboard regions** — those steps stop and wait for a human typing on the live screen.

## 2. Replay it (fast path)

For web-page examples, prefer a **full-screen browser** to reduce layout differences. Set this
state before recording and use the same state for replay; preserve an existing macro's recorded
layout. Dismiss first-run dialogs and autocomplete popups, then wait for the toolbar and page to
settle after navigation. If full-screen toolbar auto-hide moves the page, record and replay in a
maximized window with a stable toolbar. Avoid changing the window state during the workflow.

Start the recorder file as the replay driver; the recorded script must **not** be run directly.

```bash
python3 sample-rpa/gui_recorder-v7.py --exec-replay \
  sample-rpa/<timestamp>/<timestamp>.py \
  --host 127.0.0.1 --port 5900 --speed 1.0 \
  --var USER_ID=... --var USER_PW=...
```

- Secrets go in through `--var KEY=VALUE` or environment `KEY` / `RPA_VAR_KEY`; never write them
  into the macro folder, the repo, or the report.
- `--speed 2.0` halves every recorded wait. Do not change `--scale` unless the viewer's display
  scale differs from the recording.
- To let a human watch while it runs, start the sidebar (`:6081`) and set
  `RPA_CONTROL_URL=http://127.0.0.1:6081` for the replay.
- Give it a hard timeout of a few minutes plus the recorded `duration`; a hung replay means the
  target screen is not where the recording expected it.

## 3. Read the exit code, do not guess

| Code | Meaning | Next |
|---|---|---|
| `0` | every recorded step ran, including OCR checks | done — verify the outcome the task cares about (a row, a mail, a page) on the target if you can |
| `1` | runtime failure: VNC refused, missing variable value, OCR engine not installed, run aborted | read the traceback; fix connectivity/values/engine; rerun |
| `2` | bad command line: wrong path, not a `.py`, unknown flag (notably `--ocr-retries` on a v5-generated script) | fix the command |
| `3` | an OCR check failed after retries — the replay stopped and handed control to you | step 4 |

## 4. Exit `3`: take over from the failed check

The handover payload appears on stderr as a line starting `[CUA_HANDOVER] `, in the file named by
`RPA_CUA_HANDOVER_FILE`, and, when `RPA_CONTROL_URL` points at the sidebar, in the sidebar too
(`POST /api/cua/handover`, read back as `cua_handover` from `GET /api/state`). Schema
`rpa.cua_handover.v1`:

- `region_name`, `bbox` / `norm_bbox` (fractions of the recorded resolution), `expected_text`
  (or `expected_var` when masked), `detected_text`, `confidence` vs `min_confidence`,
  `attempts` / `retries`, `target: {host, port, resolution}`, `prompt`.

Do this:

1. Connect to the live screen at `target.host:target.port` (or open the noVNC viewer at
   `:6080`, or the sidebar at `:6081`).
2. Look at the region named by `region_name` — the payload says what should have been there and
   what OCR actually read (`detected_text`). Decide which it is:
   - screen is where the recording expected, OCR simply misread (fonts, glare, small text) —
     accept it and go on;
   - the screen diverged (wrong page, error dialog, empty field) — fix that state by hand.
3. Reset the handover banner with `POST /api/cua/handover/clear` if a later step depends on a
   clean state.
4. Finish the **remaining** steps yourself: take the `key_actions` entry with
   `action: "ocr_assert"` and `region` equal to `region_name`, then perform the entries with a
   greater `t` from `meta.json → cua_manifest.key_actions` — pressed points are given both in
   pixels (`x`,`y`) and normalized (`nx`,`ny`) for the recorded resolution, and any
   `credential_input` step names the `var` whose value you must resolve like a `--var`.
   If two `ocr_assert` steps share a `region` name, pick by the last step you know executed.

Do not rerun the whole macro hoping for a different result: the state it stopped on is already
mid-workflow, and replaying the macro from the top will duplicate the steps it did complete.

## 5. When a human is needed (virtual keyboard, captcha, secrets you may not hold)

A recorded virtual-keyboard step pauses itself and waits. For everything else, pause on demand:

```bash
# pause (any reason string)
curl -s -X POST "$RPA_CONTROL_URL/api/replay/pause" -H 'Content-Type: application/json' \
  -d '{"reason":"captcha","prompt":"Enter the captcha on the live screen, then click Resume."}'
# state: {"paused":bool,"action":"idle|waiting|resume|abort"}
curl -s "$RPA_CONTROL_URL/api/replay/state"
# resume, or abort the run
curl -s -X POST "$RPA_CONTROL_URL/api/replay/resume" -H 'Content-Type: application/json' -d '{"action":"resume"}'
```

While paused the replay releases held buttons and modifiers, so the human can type freely. Tell
the human exactly which window, which field, and that the run continues when they resume; wait
for them instead of aborting. `abort` ends the run with exit `1` and leaves the workflow
half-done — only use it when the run must stop.

## 6. Report

Say what you ran (`<timestamp>.py`, host:port, speed, which vars you supplied — names only), the
exit code, and what it means: completed, or stopped at OCR check `region_name` and what you did
from there. If you finished the tail of the workflow with computer use, say which steps you
performed and how you verified the end state.

## Traps

- Running `python3 sample-rpa/<timestamp>/<timestamp>.py` directly fails with
  `ModuleNotFoundError: gui_recorder`. Always go through `--exec-replay`.
- `exit 3` on a run whose stderr says `PaddleOCR is not installed` is not possible; that case is
  exit `1`. `pip install paddlepaddle paddleocr`; check with
  `--ocr-host-info`.
- Flags after the script path belong to the recorded script; `--ocr-retries` only exists in
  scripts generated by `gui_recorder-v7.py`.
- The macro is deterministic: it clicks where the recording clicked. If the layout moved, a
  re-record is correct and patching coordinates in the generated `.py` is not.
- Never commit or echo credential values; the macros are built so that values arrive at runtime.
