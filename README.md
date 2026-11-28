# RPA Sandbox

[한국어](README.ko.md)

RPA Sandbox records desktop workflows over VNC and replays them through Python and Robot Framework. The MCP server lets an AI agent find recordings, inspect inputs, run ordered stages, and review OCR failures. Agents can reuse verified steps and inspect the live screen when a checkpoint fails.

## Set up VS Code

1. Install the VSIX from the project distribution, or [build it locally](#build-the-packages). Open a trusted workspace in VS Code 1.102 or later.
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

## Run from a terminal

Create a Python 3.10+ virtual environment and install the default CPU dependencies. The desktop GUI also requires Tk.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python sample-rpa/gui_recorder-v7.py --ocr-host-info
```

Run recordings through `gui_recorder-v7.py --exec-replay path/to/workflow.py`. A recording directory contains the Python replay, Robot suite, event log, and metadata. Supply protected runtime values through the launch environment.

## Build the packages

Run `bash integrations/rpa-mcp/build.sh` with Node.js and npm available. The script writes the VSIX and MCPB to `dist/`. Use `--vsix-only` to rebuild only the VS Code extension.

See [Third-party notices](THIRD_PARTY_NOTICES.md) for dependency attribution and licensing.
