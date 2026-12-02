# RPA Sandbox

**Record a desktop task once, then replay it locally or let an AI agent run it through MCP.** Start with a dedicated Ubuntu sandbox or connect an existing VNC desktop. Your first recording does not require an AI account.

![A recorded browser workflow running in the RPA Sandbox desktop](https://raw.githubusercontent.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/main/docs/media/juice-shop-demo.jpg)

## Quick start in VS Code

[Step-by-step guide in English](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/blob/main/docs/quick-start-vsix.en.md) · [한국어 빠른 시작](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/blob/main/docs/quick-start-vsix.ko.md)

1. Install **RPA Sandbox**, open a trusted local folder you control, and click the monitor icon in the Activity Bar.
2. In **Setup & Diagnostics**, run **Create Python Environment** and **Install Required Python Packages**. Use **Choose Recordings Folder** if the workspace has no `sample-rpa`.
3. Choose **Start Workspace Container** for a local Ubuntu desktop (Docker or Podman with Compose), or **Configure VNC Target** for an existing desktop. Use **Check Environment and VNC**.
4. Search for **RPA Sandbox: Open Recorder Studio**. Choose **Focus → Take Over → Start Recording** and type a test sentence into a blank guest editor. Choose **Stop & Review → Save Workflow**.
5. Restore the blank editor. Choose **Test Replay… → Open Replay Console** and open the link. Select the saved workflow and press **Run Workflow**; verify the sentence, then check **Run History → Manual Runs**.

If Recorder Studio is unavailable, use **Create Recording** and **Open Web Console / Replay** for the browser workflow. The Command Palette can find commands even when the sidebar layout differs.

## Find your way around

| Sidebar view | Use it to |
|---|---|
| **Sandboxes** | Open desktops, choose targets for the 2×2 Multi-View, or manage named local agent sandboxes. **Workspace Connections**, **Create Recording**, and **Open Web Console / Replay** are in this view’s menu. |
| **Run History** | Browse recent manual and MCP runs by executor; expand a workflow in the editor to see its recorded stages. Older records without an executor appear as **Unknown**. |
| **Collections** | Organize recordings and browse saved workflows. |
| **Setup & Diagnostics** | Prepare the Python environment, choose a recordings folder, configure VNC, and diagnose connection or OCR issues. |

![RPA Sandbox in VS Code showing the Sandboxes, Run History, Collections, and Setup & Diagnostics views, with sample manual and agent runs in the editor](https://raw.githubusercontent.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/main/docs/media/vscode-run-history.png)

## What you get

- **Local playback.** Recorded clicks, keystrokes, and local OCR do not call a model. An agent may still use a model to select a workflow, give it inputs, or summarize the result.
- **A separate desktop.** A workspace container runs Ubuntu XFCE with its own guest home. An existing VNC desktop also works if you configure it yourself.
- **Run history.** See the executor, sandbox, outcome, and recorded stage results. A sandbox’s owner and the executor of a run are separate.
- **Optional MCP and Robot workflows.** An agent can discover recordings and execute ordered stages. Review the live desktop after an OCR failure before retrying a step that may already have run.

### Live 2×2 Multi-View

1. Open each workspace folder in VS Code and prepare its Python environment. Start its workspace container or set its own VNC target. Find **Workspace Connections** in the **Sandboxes** menu, or use the Command Palette; choose **Open Web UI** in a workspace card to open it directly.
2. Use the grid icon in **Sandboxes** (**Choose Desktops for Multi-View**) and select the desktops to include. The viewer opens in VS Code's Integrated Browser when available locally, or in your browser.
3. Grid previews are view-only. Choose **Focus & control** to operate one desktop and **Back to 2×2** to return. With more than four desktops, use **Next** and **Previous**.

![Four connected workspace desktops displayed together in the 2×2 Multi-View grid](https://raw.githubusercontent.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/main/docs/media/multiview-four-desktops.png)

See the [English illustrated guide](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/blob/main/docs/guide.en.md) or [한국어 그림 가이드](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/blob/main/docs/guide.ko.md) for the desktop app and individual control screenshots.

### Recorder Studio

![Recorder Studio in VS Code focused on a live Podman desktop with control enabled](https://raw.githubusercontent.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/a53afc4947a1781ed9920acc3de043a51c43a11d/docs/media/recorder-studio-focus.jpg)

In a trusted local VS Code window, search for **RPA Sandbox: Open Recorder Studio**,
or open it for a running agent sandbox from **Sandboxes**. Recorder Studio requires the VS Code
Integrated Browser and the workspace Python environment with noVNC. It does not require Tk.
The existing **Create Recording**, **Open Recorder GUI**, and **Open Web Console / Replay**
commands remain available.

1. **Focus:** the grid and focused view are read-only at first. Select **Full Screen**
   to enlarge the same desktop. If the Integrated Browser only expands its editor area,
   use **RPA Sandbox: Toggle VS Code Full Screen** to expand the entire VS Code window.
   Leaving either full-screen mode does not return control.
2. **Take Over:** enable mouse and keyboard input. On a local agent-owned sandbox, this also
   blocks agent input; an interrupted agent replay does not resume automatically. On a plain VNC
   workspace, the button only controls this viewer. Use **Return Control** explicitly.
3. **Start Recording:** pause ordinary capture when necessary. Use **Protected Input** for runtime
   variables, or draw a **Virtual Keypad** region to pause capture before entering a code.
   **Screen Checkpoint** can test OCR on a selected region; saved checkpoints remain strict.
4. **Stop & Review:** inspect the draft, optionally select a collection and choose **Save Workflow** to save Python plus Robot files.
   If the connection drops, look under **Review Drafts**. **Test Replay… → Open Replay Console** opens the existing noVNC
   replay console for the selected desktop. Open the resulting link, then select **Saved workflow → Run Workflow**. Saving a workflow never starts replay.
5. Use **RPA Sandbox: Close Recorder Studio** to stop Recorder Studio while preserving drafts.
   The command does not release an agent sandbox that is still under human control.

### Browser recorder and Files

**Create Recording** and **Open Web Console / Replay** open the noVNC browser sidebar. **Files → RPA Exchange** is available there on supported macOS/Linux hosts when opened for the verified, running managed sandbox. It is not available in embedded Recorder Studio or for arbitrary external VNC targets. [Files and scope](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/blob/main/docs/toolbar.en.md#files-in-rpa-exchange)

### Legacy Tkinter recorder

The standalone Tkinter recorder remains available for existing workflows. For new recordings, use Recorder Studio above. [Legacy recorder instructions](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/blob/main/docs/recorder-gui.en.md)

### Juice Shop demo

The workflow runs in Firefox on a **Debian 13 guest using VirtualBox VNC**. The demo shows the login form replay and the signed-in **Account → Logout** check.

[![Juice Shop in a Debian 13 VirtualBox guest, with the signed-in Account menu open](https://raw.githubusercontent.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/main/docs/media/juice-shop-demo.jpg)](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/download/v0.5.12/juice-shop-demo.mp4)

[Watch the MP4 demo](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/download/v0.5.12/juice-shop-demo.mp4) · [English guide](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/blob/main/docs/guide.en.md) · [한국어 가이드](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/blob/main/docs/guide.ko.md)

## OCR by platform

Linux and Windows use PaddleOCR with PP-OCRv5 recognition models for 80+ languages. macOS uses Apple Vision, with the available languages determined by the installed macOS version. Choose language codes in the recorder or use `languages` in MCP OCR calls. [PaddleOCR model documentation](https://paddlepaddle.github.io/PaddleX/latest/en/module_usage/tutorials/ocr_modules/text_recognition.html)

## Install

- **MCPB**. Install `dist/rpa-sandbox.mcpb` in an MCPB-compatible desktop client. Select the repository's `sample-rpa` directory in the bundle settings and enter the existing VNC server's host and port.
- **VS Code 1.102+**. Install from the [VS Code Marketplace](https://marketplace.visualstudio.com/items?itemName=wayfarer6.rpa-sandbox). For a manual install, run `code --install-extension dist/rpa-sandbox.vsix` or use **Extensions → Install from VSIX…**. Open a trusted workspace and click the **RPA Sandbox** monitor icon in the Activity Bar. **How to Use** reopens the Welcome walkthrough.

**macOS support.** Use macOS 13+ with Xcode Command Line Tools. The first OCR-dependent operation prepares a native Swift helper and automatically selects Apple Vision OCR. On Apple Silicon, the helper runs as ARM64 even when Python is translated. Vision manages hardware selection.

## Required display setup

Set the **VNC guest** to **1920 × 1080 (Full HD)** with **100% display scaling**. Set the recorder’s **Display Scale** to **1.0** before recording or replaying, and keep the application layout consistent.

## Set up from the VS Code sidebar

Open **Setup & Diagnostics** or search for these command names in the Command Palette.

1. Choose **Create Python Environment** to create or reuse and select `.venv` in the open workspace folder and install or verify OCR. On Windows this automatically finds Python 3.13 (64-bit), preserves incompatible environments as backups, and uses only the workspace `.venv`. On Linux/macOS, Python 3.10+ is supported and **Select Python Interpreter** selects an existing interpreter.
2. Choose **Install Required Python Packages** to prepare noVNC, its WebSocket dependencies, and Robot Framework.
3. Use **Install OCR Packages** to repair an existing environment or change its OCR backend. A working OCR backend is required for OCR tools and default MCP replay. On supported Linux or Windows x64 hosts the installer checks the NVIDIA driver and GPU, selects a compatible CUDA build, and verifies it with a Paddle tensor operation. It can use the CPU build instead. The first OCR run may download models.
4. Choose **Choose Recordings Folder** if the workspace does not already contain `sample-rpa`.
5. Choose **Configure VNC Target** and enter the host, port, and password of the existing VNC server. Press Enter with a blank password for a server without one. Restart existing web or MCP sessions to apply connection changes.
6. Choose **Check Environment and VNC** to see the Python interpreter, recordings folder, OCR package detection, and VNC protocol connectivity in the **RPA Sandbox** output channel.

For workflow credentials, provide the variable names returned by the inspect tool in the MCP process environment. For VNC authentication, the VS Code extension can use its saved password or inherit `VNC_PASSWORD`. MCPB clients can use the bundle’s VNC password field. On Windows, set the bundle Workspace to an absolute path: MCP discovers Python 3.13, prepares that workspace’s `.venv`, installs dependencies, and starts only with its interpreter. Setup logs go to `config/python-setup.log`. On other platforms, point the bundle at a Python environment with the OCR dependencies installed. From VS Code, starting the recorder or MCP server checks OCR and asks before installing or repairing packages.


On Linux and macOS, **Configure VNC Target** and the MCPB client's VNC password field save a
per-user password for the selected host and port. The shared profile is a local file readable
only by the OS user, under `$XDG_CONFIG_HOME/rpa-sandbox/vnc` (normally `~/.config/rpa-sandbox/vnc`).
Select the same host and port in each client and leave the MCPB password field blank to reuse the
profile. A non-empty MCPB password replaces the saved value when the server starts. To clear the
shared password, save a blank password in VS Code and clear any explicit MCPB password. On
Windows, each client keeps its password in its existing credential storage. Restart active
MCP and recorder sessions after changing the target or password.

OCR retries on CPU if CUDA memory is exhausted. Local processes share one CUDA OCR slot.
Processes that cannot acquire the slot use CPU OCR. Set `RPA_OCR_DEVICE=cpu` in the launch
environment to use CPU for automatic device selection.

## Share the local MCP server

The VSIX contributes a local **stdio** MCP provider; it does not publish a network endpoint. For authenticated Streamable HTTP deployment, see the separate [self-hosted server guide](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/blob/main/vps/README.md).

VS Code and MCPB start lightweight stdio adapters. Adapters using the same OS account,
compatible build, Python environment and native accelerator configuration connect to one local
worker. The worker uses a private Unix-domain socket and releases its OCR resources after one
minute with no connected adapters. Use that same Python environment in both clients to share
the worker.

Each connection keeps its own recordings folder, VNC settings, and replay credentials. Requests
run in order in the shared worker. The agent that starts a recording owns it until it stops or
that agent disconnects. Other agents can browse their recordings during that time. Retry screen reads, replay, and new recordings after the active recording ends.

## Record a workflow in VS Code

Choose **Create Recording** from the **Sandboxes** menu or the Command Palette. Fill in the title, description, target application, tags, and preconditions in the editor on the right. **Start Recording** opens the recorder’s noVNC toolbar in your browser. The first session installs the noVNC dependency into the selected virtual environment if needed. **Open noVNC in Browser** reopens a running session.

The toolbar keeps the Python recorder’s credential masking, virtual keyboard region selection, OCR region reading and verification, and metadata editing. Use **Stop Recording** in the browser or **Stop and Save** in the editor to generate the replay script, Robot wrapper, event log, and metadata. Closing the editor also saves an active recording.

Choose **Open Web Console / Replay** to view the target, select a workflow, edit metadata, export its index, or enter replay variables and run it. The browser controls replay pause, resume, and abort. Use **Replay Speed, Scale & OCR Retries** for defaults and **Show Recording & Replay Log** for subprocess output. Use **Close Web Session** before changing the console’s target or starting a new recording. The extension reuses the recorder’s existing web UI without requiring Tk or starting local x11vnc.

Choose **Open Recorder GUI** to open the original desktop recorder with the current recordings directory, VNC target, and replay defaults. The selected Python needs Tkinter and the VS Code extension host needs a graphical display.

## Agent-assisted recording and collections

Use `rpa_record_start` to create a session in the configured recordings folder. Pass a collection ID to add the saved workflow to that collection. Use the returned browser URL to watch or manually interact with the same recorder. Browser controls require the noVNC dependencies. A text-only session can set `browser: false`.

- **Observe and act**. `rpa_record_screen` returns text and OCR coordinates by default. Use `include_image: true` only when needed, and `rpa_record_input` for clicks, keys, text and scrolling. The recording browser and MCP inputs operate on the same target.
- **Credentials and regions**. `rpa_record_credential` takes a local environment variable name. Use the latest frame ID with `rpa_record_preview_region` and `rpa_record_save_region` to record OCR checkpoints or keypad regions. Set `pause: true` on a keypad region to insert a manual-entry step.
- **Save and organize**. `rpa_record_stop` exports the workflow. The VS Code recording editor can pick a collection. Open **Collections** in the sidebar to see workflow titles, hover for descriptions, or click to open the Robot suite. Edit the suite’s `Metadata    Title` and `Metadata    Description` settings and choose **Refresh Collections** to update the labels. The web console's **Collections** section can create a group, select its recordings and add or ungroup the selected recording. MCP exposes `rpa_list_collections`, `rpa_create_collection`, and `rpa_collection_member`. Use `rpa_list_workflows` with `collection_id` or `query` to narrow discovery.
- **Read replay results**. Use `rpa_read_screen` after a replay to extract current text and boxes for reporting or comparison without returning images. See the repository's `examples/juice-shop` collection.

## Robot pipelines and AI-guided repair

Connect the bundled MCP server to your AI agent. The **Run History** view menu opens the agent guide, generated Robot suites, and saved failure summaries. Select a recent run in the editor to see its stage outcomes.

On local macOS or Linux, use **Sandboxes** to pick the private MCP data directory and manually create a named sandbox. Copy the full UUID from its row. **Copy Sandbox Token…** and **Reveal Sandbox Token…** are explicit owner-only actions for handing a token to its intended agent. The list never displays a token by default. [Agent sandbox guide](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/blob/main/docs/isolated-sandboxes.en.md) · [한국어](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/blob/main/docs/isolated-sandboxes.ko.md)

1. Record each logical action via the approved VNC target and save it as a separate Python workflow.
2. Call `rpa_create_pipeline` with an ordered list of `{name, workflow, comment}` stages. The generated `workflow.robot` includes numbered stage comments. Use `rpa_run_pipeline` to run it and get the failed stage number and failure ID if replay stops.
3. Call `rpa_repair_workflow` with `action: review` and the failure ID. Ask the user to clarify the expected behavior, record the replacement stage, then use `action: propose`. After explicit approval, use `action: apply` with the proposal ID to create a revised pipeline. Review the target state before any retry.

The MCP tools keep the original recordings and pipeline. For standalone Robot execution, set `RPA_RECORDER_FILE` to the v7 recorder path, use a Python environment with Robot Framework, and run `python -m robot <pipeline-directory>/workflow.robot`. MCP can run the same suite without requiring a separate recorder path.

## Bundled Agent Skill

Both packages include the `rpa-sandbox` skill. In VS Code versions with extension-contributed skills, Copilot Chat can discover it or invoke it with `/rpa-sandbox`. MCP Skills clients can load `skill://rpa-sandbox/SKILL.md` from the server. Clients that support MCP tools can call `rpa_workflow_guide` to read the same instructions, including on older MCP protocol versions.

## MCP tools

| Tool | Function |
|---|---|
| `rpa_workflow_guide` | Read the bundled skill instructions for choosing, replaying, and recovering a workflow. |
| `rpa_list_workflows` | List timestamped workflow IDs and relative script paths. |
| `rpa_inspect_workflow` | Read resolution, credential variable names, and recorded regions. |
| `rpa_replay_workflow` | Run a workflow by ID with optional `speed`, `scale`, and `ocr_retries` overrides. |

MCP discovery and raw VNC image capture do not require OCR. Default replay and pipelines still require it. For a reviewed input-only recording with no OCR or credential steps, the operator may add the top-level literal `ALLOW_UNVERIFIED_REPLAY = True`. Only when the user requests it, pass `allow_unverified: true` to `rpa_replay_workflow`. A zero exit then reports `status: unverified`, not a verified screen or a passed run. The mode never disables saved checkpoints. Input and connection failures are still failures.

When the user wants to share the final VNC screen, add `include_image: true` to a non-credential replay for one raw MCP image. To inspect separately, use `rpa_read_screen` with `ocr: false, include_image: true`. A screenshot is evidence for separate review, not automatic verification.

Replay runs the selected local Python script with your account permissions. Use a recordings directory you trust. The result includes the exit code and the tail of the replay output. Exit code `3` also returns the OCR handover payload when emitted. Use `RPA_REPLAY_TIMEOUT` to override the default 120-second limit. Set `RPA_CONTROL_URL` when using a replay that requires virtual-keyboard confirmation through the recorder sidebar.

## Build

Run `./integrations/rpa-mcp/build.sh` from the repository. The build uses Node.js and npm to package the same headless server and recorder into both formats. Pass `--vsix-only` to rebuild just the VS Code extension.

The original RPA Sandbox code is MIT licensed. The installed package includes `LICENSE` and
`THIRD_PARTY_NOTICES.md`. OCR engines and model weights, x11vnc, and noVNC retain their
respective upstream licenses.

## Illustrated guides and demo

The repository includes [an English guide](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/blob/main/docs/guide.en.md) and [a Korean guide](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/blob/main/docs/guide.ko.md) with Recorder GUI screenshots. The [project README](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent#demo-on-debian-13-and-virtualbox-vnc) shows the Debian 13 and VirtualBox VNC demo.


## Release automation

GitHub Actions runs packaging checks and Robot dry-runs for pull requests and pushes to
`main`. A `v*` tag must match the VSIX version in `package.json`. The release job builds
both packages, publishes GitHub release assets, and publishes the MCPB checksum and metadata
to the official MCP Registry using GitHub OIDC.

For Open VSX, register `.github/workflows/release.yml` as a trusted publisher and set
`OPEN_VSX_TRUSTED_PUBLISHING` to `true`. When Open VSX provides a pending registration code,
store it temporarily as the `OPEN_VSX_REGISTRATION_CODE` repository secret. Remove it after
the first successful publication. Use `OPEN_VSX_TOKEN` as a fallback when Trusted
Publishing is disabled. Bump both package versions before tagging a release. The registry
metadata is generated from the exact GitHub release asset.

## Workspace container sandbox

The VS Code Welcome walkthrough includes **Start a workspace sandbox container**. Choose a workspace, install/select its Python, and start the user's Docker or Podman engine. **Start Workspace Container** builds an Ubuntu XFCE desktop and saves its VNC endpoint in workspace settings. **Workspace Container Status** and **Stop Workspace Container** inspect or stop it; the guest home remains under `sandbox/volumes/`. Build logs are under `sandbox/`. No sudo is invoked.

Standalone MCP hosts can set `RPA_WORKSPACE` to the absolute workspace path and call `rpa_sandbox_status`, `rpa_sandbox_start` (`engine`: `docker` or `podman`, `mode`: `cpu`, `mesa`, or `nvidia`), and `rpa_sandbox_stop`. Start automatically connects later MCP screen reads and replays to the container. The desktop app uses the same workspace configuration and Compose controller. Stop before changing engine or graphics mode. Docker Compose or a Podman Compose provider must be installed. VM lifecycle management is outside this feature.

### Sandboxes and Run History

Open **RPA Sandbox → Sandboxes**. Select a named local sandbox to open its
desktop, start recording, or open its replay console. The grid button lets you
select desktops for Multi-View (four per page); the desktop opens in VS Code's
Integrated Browser when available, or in your browser otherwise. Grid previews
are view-only until you focus a tile. Use the sandbox's context menu to stop it
without deleting its data or to permanently remove it after confirmation.
Workspaces and connection setup remain available in the view's overflow menu
and in **Setup & Diagnostics**.

**Run History** lists recent manual replays from the VSIX recorder/console and
MCP replay or pipeline runs. Select **Manual Runs**, or expand **Agent Runs** and select an agent, to
filter the editor tab. The executor is independent of the sandbox's owner. A
named isolated MCP run uses the agent label associated with its authenticated
sandbox; a shared MCP connection without a known agent name displays
**Agent · Name not recorded**. Older records without executor metadata remain
**Unknown**. Expanding a script in the editor tab shows its recorded stages.
Direct terminal runs outside the extension are not captured by this view.
