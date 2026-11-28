# RPA-SANDBOX for AI Agent

[한국어](README.ko.md)

RPA Sandbox records desktop workflows over VNC and replays them through Python and Robot Framework. The MCP server lets an AI agent find recordings, inspect inputs, run ordered stages, and review OCR failures. Agents can reuse verified steps and inspect the live screen when a checkpoint fails.

**A person or a frontier LLM can author a workflow once and hand it to a smaller model to run.** For example, a person can write a Python login script by hand, record the steps over noVNC, or ask a larger model to write a replay with coordinate clicks and a signed-in checkpoint. The author tests it in a fresh session and saves it. A lightweight agent then finds the workflow through MCP, supplies the inputs for this run, and reads the result. The recorder handles the clicks. If a changed screen fails an OCR check, the author can use the failed stage and current screen to repair the workflow.

[Use the noVNC RPA Toolbar](docs/toolbar.en.md) · [Use the Tkinter Recorder GUI](docs/recorder-gui.en.md)

On Linux and Windows, PaddleOCR uses PP-OCRv5 models with **80+ recognition languages**, letting you verify desktop workflows across many locales. Choose the target’s language codes for OCR, such as `en`, `ko`, `ja`, `zh`, `es`, `ar`, `hi` or `ru`. Recognition quality depends on the selected model and screen layout. [PP-OCRv5 recognition models](https://paddlepaddle.github.io/PaddleX/latest/en/module_usage/tutorials/ocr_modules/text_recognition.html)

## Demo on Debian 13 and VirtualBox VNC

[![Watch the Juice Shop login demo in a Debian 13 VirtualBox guest](docs/media/juice-shop-demo.jpg)](docs/media/juice-shop-demo.mp4)

[Watch the demo (MP4, 2:38)](docs/media/juice-shop-demo.mp4) · [Detailed English guide](docs/guide.en.md) · [한국어 상세 가이드](docs/guide.ko.md)

The demo uses VS Code and MCP to replay a saved Juice Shop workflow against Firefox in a **Debian 13 VirtualBox guest**, connected through **VirtualBox VNC**. Around **0:40**, replay fills the form but leaves it open, demonstrating the original submit issue. Around **2:00**, replay starts from the guest desktop and opens Firefox. Around **2:21**, the updated flow submits from the password field, and around **2:30** the **Account → Logout** menu confirms sign-in. The published clip masks account fields and omits the chat panel and audio.

## AltoroJ banking demo

An agent reads balances and fills a transfer form in the customer UI. After review, the collection verifies the receipt with OCR and reconciles the debit and credit IDs. [Run the example](examples/altoroj/README.md) · [Watch the transfer](docs/media/altoroj-collection.mp4)

## Tested with Beam Free, with less model work after setup

The Juice Shop workflow ran through MCP with **Beam Free**. Once a workflow is recorded,
the model selects it and reads the result. Recorded VNC replay handles clicks and keystrokes,
and local OCR checks the result. That reduces the need for per-step screen analysis, image
inputs, and model decisions on repeat runs, making saved workflows practical for lightweight
agents.

![OpenCode reports US$0.00 across three RPA test agents](docs/media/opencode-rpa-usage.png)

The OpenCode screenshot reports **US$0.00** across three RPA test agents. It shows about
**964,800 tokens excluding cache reads** and **4.68 million including them**. The totals include
multiple sessions and do not measure per-run token savings against direct computer use.

## Quickstart prompt for Codex or Claude

Paste this into Codex or Claude to connect the local MCP server:

```text
Install RPA Sandbox MCP for this project using the latest published release:
https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/latest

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

1. Install the VSIX from [GitHub Releases](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/latest), or [build it locally](#build-the-packages). Open a trusted workspace in VS Code 1.102 or later.
2. In **RPA Sandbox → Setup**, use **Create Python Environment** to create a workspace `.venv` with OCR, or select an existing Python 3.10+ interpreter. Use **Install Required Python Packages** to install the viewer and Robot Framework. Use **Install OCR Packages** to select or repair the CPU/CUDA backend.
3. Use **Choose Recordings Folder** and **Configure VNC Target**. Leave the VNC password blank if the server does not require one.
4. Set the VNC guest to **1920 × 1080**, **100% display scaling**, and recorder **Display Scale 1.0**. Start the VNC server separately. The recorder's local x11vnc auto-start is off by default.
5. Use **Check Environment and VNC** and open **How to Use** for the walkthrough.

## Record and run

- **Create Recording** opens a recording editor and lets you choose a collection. Starting the recording opens the noVNC viewer. Use **Recorder GUI** for the desktop interface.
- **Collections** shows recording titles from the Robot files. Open a title to inspect the suite, or use the collection's edit action to add or remove membership.
- **AI Agent** shows recent results, Robot pipelines and failures. An OCR failure includes the stage and checkpoint so the agent can inspect the live state before retrying.
- **Set Workflow Input** stores per-folder runtime values in VS Code SecretStorage. Restart the MCP connection after changing a runtime input.

## Use MCP

Use the VS Code extension's MCP provider or install the MCPB in a compatible client. Configure the Python interpreter, recordings folder, and VNC target. Local clients using the same build and Python environment share a worker. Each connection keeps its own settings and input values.

The [Juice Shop example](examples/juice-shop/README.md) includes a staged login pipeline and other recordings for a local lab. Choose `examples/juice-shop` as the recordings folder to use that collection. See the [integration guide](integrations/rpa-mcp/README.md) and [bundled agent skill](integrations/rpa-mcp/skills/rpa-sandbox/SKILL.md) for tool details.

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
