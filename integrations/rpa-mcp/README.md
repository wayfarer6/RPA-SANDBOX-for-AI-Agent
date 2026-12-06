# RPA Sandbox for VS Code

**Record the work once. Replay it. Take over when it needs you.**

Robotic process automation (RPA) saves the clicks and keystrokes you use to do a desktop task so you can run those steps again. RPA Sandbox brings recording and replay into VS Code. Start with an Ubuntu desktop in Docker or Podman, or use a VNC desktop you already have. No AI account is needed for your first local workflow.

**You can step in midway.** In Recorder Studio, select **Focus → Take Over** to operate the desktop yourself. On supported local agent-owned sandboxes, takeover also blocks agent input while you are in control. **Return Control** gives control back; an interrupted agent replay does not resume by itself. On an external VNC desktop, takeover controls this viewer only; it cannot pause unrelated agents.

![Recorder Studio in VS Code focused on a live Podman desktop with controls visible](https://raw.githubusercontent.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/a65e949037cf22a159181a4742d67f0d4322592e/docs/media/recorder-studio-focus.jpg)

[Quick Start in English](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/blob/main/docs/quick-start-vsix.en.md) · [한국어 빠른 시작](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/blob/main/docs/quick-start-vsix.ko.md) · [Illustrated guide](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/blob/main/docs/guide.en.md)

## Your first recording, from a blank editor

1. Install **RPA Sandbox**, open a trusted local folder, and click the monitor icon in the Activity Bar. If the icon is hidden, look under **…**.
2. Open **RPA Sandbox: How to Use** from the Command Palette. In the Welcome walkthrough, run **Create Python Environment** and **Install Required Python Packages** for this folder, even if the walkthrough already shows checkmarks. The same commands are under **Setup & Diagnostics**. If there is no `sample-rpa` folder, use **Choose Recordings Folder**.
3. Run **Start Workspace Container** to create an Ubuntu desktop with Docker or Podman and Compose. Already have a test desktop? Use **Configure VNC Target** instead. Run **Check Environment and VNC**.
4. Search for **RPA Sandbox: Open Recorder Studio** in the Command Palette. On the desktop tile, click **Focus → Take Over**. Open a blank text editor in the guest, click **Start Recording**, and type a line. Use **Stop & Review → Save Workflow** to save it.
5. Return to a blank editor of the same size. Select **Test Replay… → Open Replay Console**, open the resulting link, choose the saved workflow, and click **Run Workflow**. Check that the line appears, then look under **Run History → Manual Runs**. “Workflow completed” means the recorded inputs finished; verify the result in the guest app.

Recorder Studio requires a trusted local VS Code window with Integrated Browser and the Python environment's noVNC dependencies. If Integrated Browser is unavailable, use **Create Recording** and **Open Web Console / Replay**. For repeatable screen coordinates, start with a **1920 × 1080** guest at **100%** scaling and recorder **Display Scale 1.0**.

## Start a local agent sandbox from the sidebar

On macOS and Linux, open a trusted local workspace, prepare Python with the Welcome walkthrough above, and click **+** in **Sandboxes**. Enter the agent and optional sandbox names, select Docker or Podman, then choose **Create & Start**. The extension creates private local storage if you have not chosen one. First launch can take several minutes while the engine builds or downloads the image.

If startup fails, retry **Start Sandbox** on the same sidebar entry. Once it is running, use **Open Desktop**. If the screen does not open, run **Install Required Python Packages** again; it prepares the workspace dependencies and, on supported local platforms, a separate private viewer environment outside the project. You do not need to rebuild a running container for a Python dependency warning. If the VS Code Python extension independently warns about its interpreter, select the workspace’s `.venv` for that extension or dismiss the notification if it covers the Integrated Browser.

## See what is running and who ran it

- **2×2 Multi-View:** watch several connected desktops from one grid. Grid previews are view-only. Choose **Focus & control** to work on one desktop, then **Back to 2×2** to return.
- **Recorder Studio:** review a capture before saving it as Python and Robot Framework files. Use **Protected Input** for runtime variables, **Pause Capture** around prompts, or **Screen Checkpoint** to check a selected region.
- **Run History and Collections:** organize related workflows and find manual or agent runs. Executor, sandbox, and outcome are separate; older runs with no executor are labeled **Unknown**.

![Four connected desktops in Multi-View's view-only 2×2 grid](https://raw.githubusercontent.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/a65e949037cf22a159181a4742d67f0d4322592e/docs/media/multiview-four-desktops.png)

![VS Code Run History showing the executor, sandbox, and result as separate columns](https://raw.githubusercontent.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/a65e949037cf22a159181a4742d67f0d4322592e/docs/media/vscode-run-history.png)

The recording, save, replay, focused control, and **Manual Runs** flow was exercised on macOS with a real Podman guest. That desktop smoke test does not imply that arbitrary websites, app states, or hosting configurations replay unchanged.

## Optional next steps

| If you want to… | Start here |
|---|---|
| Run workflows with an agent | Use the local stdio MCP provider in VS Code. For a separate server or HTTP deployment, use the [self-hosting guide](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/blob/main/vps/README.md). |
| Transfer files | Use **Files → RPA Exchange** in the noVNC browser sidebar on a [supported managed target](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/blob/main/docs/toolbar.en.md#files-in-rpa-exchange). It is not part of embedded Recorder Studio or arbitrary external VNC connections. |
| Set up OCR or connect another desktop | See [Setup and workspace connections](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/blob/main/docs/sandbox/workspace.en.md) and the [full guide](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/blob/main/docs/guide.en.md). |
| Use an older standalone recorder | See the [Tkinter recorder instructions](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/blob/main/docs/recorder-gui.en.md). |

Recorded clicks and keystrokes replay locally without invoking a model. An optional agent may use a model to choose a workflow, supply inputs, or interpret the result.

## Demonstrate a workflow

Say “I'll make it myself” or “내가 만들게” to a connected MCP agent. On a personal workspace the agent can call `rpa_record_start` with `open_browser=true` to open a recording tab on the host. Show the clicks and typing inside the VNC view, protect secrets and stop to save. Check the steps before replay. Private sandboxes use Take Control in Recorder Studio.
