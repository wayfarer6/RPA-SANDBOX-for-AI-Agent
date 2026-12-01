# Electron Workflows prototype

This experiment is separate from the shipping Tk desktop app. It applies the same card and details design across Home, Sandboxes, Workflows, Run History, Agent Connection and Settings & Diagnostics. The library design works with 56 px folder/collection icons, search, folder organization,
collection CRUD, custom icons and workflow membership. It uses the existing
recording database and never executes recordings when browsing or editing.
The initial example collections are synthetic and may be empty.

## Build and smoke test locally

1. Stage the bundled runtime and RPA backend as described in
   [Embedded Python](../../docs/electron-python-runtime.md).
2. In this directory, run `npm ci` and `npm exec -- install-electron` to fetch
   the pinned Electron binary.
3. Set `RPA_ELECTRON_RESOURCES` to the absolute directory produced by the
   runtime stager and run `npm start`. Use **Open Recordings Folder…** to opt in
   to an existing recording library; use a copy when testing edits.
4. Use `npm test` for the Python-backed storage test.
   To exercise the actual Electron renderer, choose a disposable profile:
   `RPA_ELECTRON_TEST_PROFILE="$(mktemp -d)" npm start -- --collection-smoke`.

### Local macOS app bundle

With a staged runtime, run `node package-mac-prototype.cjs /absolute/output-dir`.
The app copies Electron and its Python into the same bundle and uses an absolute
interpreter path. It is an ad-hoc-signed candidate, not a notarized installer
or a production release. The supported build environment for this check is
Apple Silicon macOS; Windows and Linux still need installer tests. No Docker
daemon is started just by opening the app.

The shell has controls for external VNC record/replay, Docker/Podman CPU sandbox
setup, Multi-View, private local stdio and optional loopback MCP HTTP, and
collection ZIP import/export. These actions stay scoped to the chosen recording
library and Electron app profile. The current shipping Desktop and Electron
profiles are separate; open the existing recordings folder to use that library.

### Mac test scope

To exercise the app bundle's real noVNC UI through a disposable loopback RFB
fixture, set `RPA_ELECTRON_TEST_PROFILE` to a freshly created directory and run
the app binary with `--collection-smoke`, `RPA_ELECTRON_PACKAGED_SMOKE=1`, and
`RPA_ELECTRON_FULL_SMOKE=1`. This checks that the newly recorded workflow
contains Python and Robot exports, then replays the same input to that fixture.
Set `RPA_ELECTRON_PARITY_SMOKE=1` to also check bundled example import, two
Multi-View tiles and token enforcement on the loopback MCP listener. These
checks do not boot a container or verify remote access.

For a real container test, start Docker Desktop or `podman machine start`
first, then use the following command for each engine (prefer one running
engine at a time on low-memory machines). The fresh profile keeps test
containers and app state separate from existing sandboxes.

```sh
export RPA_ELECTRON_TEST_PROFILE="$(mktemp -d "$HOME/rpa-smoke.XXXXXX")"
export RPA_ELECTRON_PACKAGED_SMOKE=1
export RPA_ELECTRON_MANAGED_SMOKE=docker  # or podman
"/absolute/output/RPA Sandbox Prototype.app/Contents/MacOS/Electron" --collection-smoke
```

The test starts the Ubuntu CPU sandbox from the app's **Sandboxes** page,
checks that its password-protected noVNC viewer renders the guest desktop,
and stops it without deleting its files. Podman on macOS uses an installed
Compose provider; the app includes the standard macOS tool locations in the
backend search path, even when launched without a shell profile.

The renderer is sandboxed and has no Node access. It can request only named
collection actions through a narrowly scoped preload bridge and bundle-local
UI; it does not browse remote content. See [Electron Security](https://www.electronjs.org/docs/latest/tutorial/security).

### Integrated Recorder and Multi-View

In **Sandboxes → Open Multi-View**, the grid is view-only. Select a tile to
focus one desktop, then select **Start Recording**. A recording pins that
target until stopped. **Stop & Review** creates a private draft, not a
published workflow. **Save Workflow** generates Python and Robot files in
the chosen library. You can reopen complete events from an interrupted draft
from **Open Draft Workspace**. Recordings are not replay-verified by saving.

**Screen Checkpoint** uses the pixels of the displayed VNC canvas, not the
surrounding viewport. Drag around the text and test the crop. Current checks
are strict when saved; if OCR is unavailable or does not match, no checkpoint
is added. An input-only recording still works without OCR. **Protected Input**
is for keyboard entry: it stores a variable binding, not raw keys, and does not
offer OCR while active. It is not a screen-redaction tool or a virtual-keypad
recorder.

**View Local Agent Sandboxes** shows running sandboxes created under this
desktop's private MCP root. They stay view-only until **Take Control**.
MCP desktop input and screen reads are blocked during takeover. A running
replay stops before its next input and reports the takeover; it does not
restart automatically. Select **Return Control** when finished. Takeover
survives closing a window, so the agent cannot silently regain control.
The self-hosted operator can use `rpa-sandbox sandbox takeover UUID` and
`rpa-sandbox sandbox release-control UUID` on a build with this MCP update.
The standalone Multi-View web UI remains separate from Electron.

The `RPA_ELECTRON_STUDIO_SMOKE=1` variant of the packaged smoke test operates
two isolated loopback desktops, checks the noVNC canvas at two window sizes,
adds English/Korean checkpoints, verifies a wrong crop is rejected, checks
paused and protected input, then verifies save and disconnect recovery.
