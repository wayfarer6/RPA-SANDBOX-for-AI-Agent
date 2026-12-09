# RPA Sandbox

[한국어](README.ko.md) · [Choose a download](docs/quickstart.en.md) · [All releases](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases) · [Documentation](docs/README.md) · [Examples](examples/README.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

## Beginner installation videos

Watch the setup and your first recording on Windows, macOS, or Linux Mint. Follow the same editor steps in VSCodium and VS Code.

| Installation path | English MP4 | 한국어 MP4 |
| --- | --- | --- |
| VSCodium / VS Code | [Watch · 2:16](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/download/v0.5.47/RPA-Sandbox-code-en-FHD.mp4) | [보기 · 2:16](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/download/v0.5.47/RPA-Sandbox-code-ko-FHD.mp4) |
| RPA Desktop | [Watch · 2:14](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/download/v0.5.47/RPA-Sandbox-desktop-en-FHD.mp4) | [보기 · 2:14](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/download/v0.5.47/RPA-Sandbox-desktop-ko-FHD.mp4) |

[Play the English series on X](https://x.com/SeongHunSe41571/status/2130523701544398861) · [X에서 한국어 시리즈 보기](https://x.com/SeongHunSe41571/status/2130523051678896465)

### Tested with a 4 GB VRAM GPU

Local Qwen 3.5 4B ran through LM Studio on an RTX 3050 Laptop GPU with 4 GB of VRAM. In the Debian 13 demo, Qwen Code used RPA Sandbox MCP to replay a saved workflow and returned exit code 0.

A frontier model can author and verify RPA scripts first. At run time, the smaller local model can inspect the workflow library, choose a script that matches the current task and screen state, and supply the inputs for that run. If a visual checkpoint fails, inspect the changed screen before choosing the next action.

Show RPA Sandbox how to complete a task by clicking and typing inside a sandbox desktop. Save the steps, review them and replay them later. Your first recording needs no AI account.

| Goal | Start here |
| --- | --- |
| Record and replay a workflow | [VS Code](docs/quick-start-vsix.en.md) · [Desktop app](docs/quick-start-desktop.en.md) |
| Say “Start recording” in OpenBot | [Install the dedicated recorder agent](integrations/openbot-recorder/README.md) |
| Give an AI agent access to saved workflows | [Connect OpenBot over MCP](docs/integrations/openbot/README.md) · [Isolated sandboxes](docs/sandbox/isolated-sandboxes.en.md) |

**[VS Code quick start · 28 seconds · v0.5.45](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/download/v0.5.45/RPA-Sandbox-VSCode-Quick-Start.mp4)**

See a fresh VS Code setup connect to a real Podman desktop, then take control inside Recorder Studio.

[![Recorder Studio connected to a live Podman desktop in VS Code. Click to watch the demo.](docs/media/vscode/vscode-quick-start-demo.jpg)](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/download/v0.5.45/RPA-Sandbox-VSCode-Quick-Start.mp4)

## Start with one line of text

1. **Install RPA Sandbox.** Use the [VS Code extension](https://marketplace.visualstudio.com/items?itemName=wayfarer6.rpa-sandbox) or the [standalone desktop app](docs/quick-start-desktop.en.md). In VS Code, open a trusted local folder and click the RPA Sandbox monitor icon. If it is hidden, look under **…**.
2. **Connect a test desktop.** In VS Code, open the Command Palette and choose **RPA Sandbox: How to Use**. In the Welcome walkthrough, click **Create Python Environment**, then **Install Required Python Packages**. Start Docker or Podman, then use **Setup & Diagnostics → Start Workspace Container**. On Windows, run the engine in Linux containers mode. The first build can take several minutes. The macOS video shows the separate **Sandboxes → + → Create & Start** flow for an agent-owned sandbox. If you already have a VNC desktop, use **Configure VNC Target** instead.
3. **Record and replay.** Open **Recorder Studio**, select **Focus → Take Over**, and open a blank text editor inside the guest. Record yourself typing one line and choose **Stop & Review → Save Workflow**. Clear the starting document, open **Test Replay… → Open Replay Console**, choose the saved workflow, and press **Run Workflow**. Check that your line appears in the guest. The [illustrated guide](docs/guide.en.md#recorder-studio) shows each screen.

![Four live sandbox desktops in the view-only Recorder Studio grid](docs/media/recorder/recorder-studio-grid.jpg)

## Step in without leaving the workspace

**Focus** enlarges one desktop without sending input. **Take Over** lets you use the guest mouse and keyboard, and **Return Control** releases control again. On supported managed sandboxes, takeover blocks agent inputs routed through RPA Sandbox. It does not pause unrelated agents on an external VNC desktop, and an interrupted run does not restart automatically. Check the current screen before retrying.

[Recorder controls and RPA Exchange](docs/toolbar.en.md) · [Workspace setup and supported runtimes](docs/sandbox/workspace.en.md) · [Optional self-hosted MCP](vps/README.md) · [Agent sandbox isolation](docs/sandbox/isolated-sandboxes.en.md)

**MCP directory listings**

[![Glama](https://glama.ai/mcp/servers/wayfarer6/RPA-SANDBOX-for-AI-Agent/badges/score.svg)](https://glama.ai/mcp/servers/wayfarer6/RPA-SANDBOX-for-AI-Agent)
[![Listed on mcpservers.org](https://mcpservers.org/badge.svg)](https://mcpservers.org/servers/wayfarer6/rpa-sandbox-for-ai-agent)
[![Listed on mcp.site](https://mcp.site/badge/rpa-sandbox)](https://mcp.site/servers/rpa-sandbox)

Listing approvals were received on November 30, 2026 (KST). Glama's separate quality checks and search visibility have not been verified.

## Use a VNC virtual machine as a sandbox

When a hypervisor provides a reachable VNC display, RPA Sandbox can connect to its Windows, Linux, or macOS guest as a working sandbox. The desktop app and MCP server run on the host; recording and replay use the guest's screen and input through VNC. The bundled Ubuntu container connects the same way. Match the guest's resolution and scaling to the recording when replaying saved coordinates.

```mermaid
flowchart LR
    Agent[AI agent / MCP client] --> App[RPA Sandbox desktop app and MCP server]
    User[User / noVNC sidebar] --> App
    App -->|Screen reads · pointer/keyboard input| VNC[VNC endpoint]
    VNC --> VM[Hypervisor or container]
    VM --> Guest[Windows · Linux · macOS guest]
    Guest --> Target[Browser or target app]
```

**A person or a frontier LLM can author a workflow once and hand it to a smaller model to run.** For example, a person can write a Python login script by hand, record the steps over noVNC, or ask a larger model to write a replay with coordinate clicks and a signed-in checkpoint. The author tests it in a fresh session and saves it. A lightweight agent then finds the workflow through MCP, supplies the inputs for this run, and reads the result. The recorder handles the clicks. If a changed screen fails an OCR check, the author can use the failed stage and current screen to repair the workflow.

[Use the noVNC RPA Toolbar](docs/toolbar.en.md) · [Use Recorder Studio in VS Code](docs/guide.en.md#recorder-studio)

On Linux and Windows, PaddleOCR uses PP-OCRv5 models with **80+ recognition languages**, letting you verify desktop workflows across many locales. Choose the target’s language codes for OCR, such as `en`, `ko`, `ja`, `zh`, `es`, `ar`, `hi` or `ru`. Recognition quality depends on the selected model and screen layout. [PP-OCRv5 recognition models](https://paddlepaddle.github.io/PaddleX/latest/en/module_usage/tutorials/ocr_modules/text_recognition.html)

## Tested with Beam Free, with less model work after setup

The Juice Shop workflow ran through MCP with **Beam Free**. Once a workflow is recorded,
the model selects it and reads the result. Recorded VNC replay handles clicks and keystrokes,
and local OCR checks the result. That reduces the need for per-step screen analysis, image
inputs, and model decisions on repeat runs, making saved workflows practical for lightweight
agents.

![OpenCode reports US$0.00 across three RPA test agents](docs/media/integrations/opencode-rpa-usage.png)

The OpenCode screenshot reports **US$0.00** across three RPA test agents. It shows about
**964,800 tokens excluding cache reads** and **4.68 million including them**. The totals include
multiple sessions and do not measure per-run token savings against direct computer use.

## Quickstart prompt for Codex or Claude

Paste this into Codex or Claude to connect the local MCP server:

```text
Install RPA Sandbox MCP for this project using rpa-sandbox.mcpb from the latest
GitHub release that includes an MCPB asset:
https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases

Use the MCPB if your host supports it. Otherwise extract the bundle and register
server/server.py as a local stdio MCP server using a Python virtual environment with
the project’s OCR dependencies and Robot Framework. Follow the repository setup guide
for the platform. Reuse my existing recordings folder and VNC target if configured.
Otherwise use examples/juice-shop for discovery and ask me which VNC target and Juice Shop base URL to use.
Keep the VNC password in the host's protected settings.

After connecting, call rpa_list_pipelines to verify MCP access and tell me what
workflows are available. Wait for my request before replaying anything.
```

## Set up VS Code

1. Install from the [VS Code Marketplace](https://marketplace.visualstudio.com/items?itemName=wayfarer6.rpa-sandbox). For manual installation, download the VSIX from [GitHub Releases](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/latest), or [build it locally](#build-the-packages). Open a trusted workspace in VS Code 1.102 or later.
2. In **RPA Sandbox → Setup & Diagnostics**, use **Create Python Environment** to create a workspace `.venv` with OCR, or select an existing Python 3.10+ interpreter. Use **Install Required Python Packages** to install the viewer and Robot Framework. Use **Install OCR Packages** to select or repair the CPU/CUDA backend.
3. Use **Choose Recordings Folder** and **Configure VNC Target**. Leave the VNC password blank if the server does not require one.
4. Set the VNC guest to **1920 × 1080**, **100% display scaling**, and recorder **Display Scale 1.0**. Start the VNC server separately. The recorder's local x11vnc auto-start is off by default.
5. Use **Check Environment and VNC** and open **How to Use** for the walkthrough.

## Record and run

- Use **RPA Sandbox: Open Recorder Studio** in a trusted local VS Code window with Integrated Browser. Choose **Focus → Take Over → Start Recording → Stop & Review → Save Workflow**. For browser capture, **Create Recording** still opens the noVNC recorder.
- **Collections** shows recording titles from the Robot files. Open a title to inspect the suite, or use the collection's edit action to add or remove membership.
- **Run History** separates manual and agent runs. Its menu links to Robot pipelines and replay failures for reviewing the stage and checkpoint before retrying.
- **Set Workflow Input** stores per-folder runtime values in VS Code SecretStorage. Restart the MCP connection after changing a runtime input.

## Use MCP

[Connect a self-hosted Rakazo bot to RPA Sandbox and replay Google Home with fewer CUA decisions](docs/integrations/rakazo-integration.en.md) · [한국어](docs/integrations/rakazo-integration.ko.md)

Use the VS Code extension’s local stdio MCP provider or install the MCPB in a compatible client. To expose an authenticated service rather than a local extension provider, follow the [self-hosted MCP server guide](vps/README.md). Configure the Python interpreter, recordings folder, and VNC target. Local clients using the same build and Python environment share a worker. Each connection keeps its own settings and input values.

The [Juice Shop example](examples/juice-shop/README.md) includes a staged login pipeline and other recordings for a local lab. Choose `examples/juice-shop` as the recordings folder to use that collection. See the [integration guide](integrations/rpa-mcp/README.md) and [bundled agent skill](integrations/rpa-mcp/skills/rpa-sandbox/SKILL.md) for tool details.

The [RPA Bank / Gildong Bank example](examples/gildong-bank/README.md) provides bilingual banking apps and a financial rate comparison page. Run both banks with Python 3 and access them from your VNC desktop over the network.

[Watch the English banking demo](docs/media/gildong-bank/demo.en.mp4) · [한국어 영상](docs/media/gildong-bank/demo.ko.mp4) · [Screenshot walkthrough](docs/examples/banking-agents.en.md) · [Windows / VirtualBox setup](docs/sandbox/windows-virtualbox-vnc.en.md)

Compare net interest, redeem and reinvest: [smart deposit strategy](docs/examples/deposit-strategy.en.md).


![Two bank desktops observed through RPA Sandbox Multi-View](docs/media/gildong-bank/multiview.png)

On **macOS 13+**, install Xcode Command Line Tools. The MCP server builds a native Swift helper and selects **Apple Vision OCR** at startup. On Apple Silicon, the helper runs as ARM64 even when Python runs under Rosetta. Vision manages device selection. Use `--ocr-host-info` to see the languages supported by the current version of macOS. Linux and Windows use PaddleOCR.

## Run from a terminal

Create a Python 3.10+ virtual environment and install the platform-specific dependencies. The desktop GUI also requires Tk.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python sample-rpa/gui_recorder-v7.py --ocr-host-info
```

Run recordings through `gui_recorder-v7.py --exec-replay path/to/workflow.py`. A recording directory contains the Python replay, Robot suite, event log, and metadata. Supply protected runtime values through the launch environment.

## Build the packages

Run `bash integrations/rpa-mcp/build.sh` with Node.js and npm available. The script writes the VSIX and MCPB to `dist/`. Use `--vsix-only` to rebuild only the VS Code extension.

## License

The original RPA Sandbox code is [MIT licensed](LICENSE). OCR engines and model weights,
x11vnc, and noVNC retain their upstream licenses. See [Third-party notices](THIRD_PARTY_NOTICES.md).
