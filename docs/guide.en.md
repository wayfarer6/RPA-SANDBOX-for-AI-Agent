# RPA Sandbox user guide


On Windows, setup automatically finds **Python 3.13 (64-bit)** and uses only the workspace `.venv` interpreter. An incompatible existing `.venv` is backed up before replacement. [Download the Python installer (.exe)](https://www.python.org/ftp/python/3.13.16/python-3.13.16-amd64.exe) with pip and Tcl/Tk enabled. In VS Code, use **Setup → Create Python Environment**; a global interpreter cannot replace the workspace interpreter on Windows.

Windows MCP also requires an absolute `RPA_WORKSPACE` (the bundle Workspace setting). Startup finds Python 3.13, backs up incompatible environments, installs workspace dependencies, and runs only `.venv/Scripts/python.exe`. Setup output is saved in `config/python-setup.log`.

[Start a workspace container from VSIX Welcome](sandbox/workspace.en.md)
[Using the noVNC RPA Toolbar](toolbar.en.md) · [Using the Tkinter Recorder GUI](recorder-gui.en.md)

[한국어](guide.ko.md) · [Project README](../README.md)

Use this guide to set up a VNC target, record with the VS Code extension or the **Recorder GUI**, and replay a verified Robot workflow.

[Watch the walkthrough with Korean and English captions · 1:09](media/robot-vnc-setup.mp4)

## Full noVNC recordings

Each recording shows the full guest pane and RPA Toolbar with Korean and English captions. Identifying details are masked in the public copies.

| Scenario | Full recording | What to watch for |
| --- | --- | --- |
| KeePassXC | [▶ 0:25](https://cdn.jsdelivr.net/gh/wayfarer6/RPA-SANDBOX-for-AI-Agent@7130f3976220e2e5b844069d430dfb38776e0102/docs/media/passkey-full.mp4) · [MP4](media/passkey-full.mp4) | Confirm the site in KeePassXC, authenticate with the saved passkey, and verify the signed-in page. |
| AltoroJ | [▶ 1:22](https://cdn.jsdelivr.net/gh/wayfarer6/RPA-SANDBOX-for-AI-Agent@7130f3976220e2e5b844069d430dfb38776e0102/docs/media/altoroj-full.mp4) · [MP4](media/altoroj-full.mp4) | Sign in with coordinate clicks, check balances, transfer $1.00 from Checking to Savings, and reconcile the receipt and ledger. |
| Juice Shop | [▶ 0:30](https://cdn.jsdelivr.net/gh/wayfarer6/RPA-SANDBOX-for-AI-Agent@7130f3976220e2e5b844069d430dfb38776e0102/docs/media/juice-shop-full.mp4) · [MP4](media/juice-shop-full.mp4) | Start at the login form and verify the account email and Logout in the account menu. |

## 1. Prepare the target desktop

For a new installation, follow [UTM or VirtualBox setup](sandbox/vm.en.md), [guest auto-login and power settings](sandbox/guest.en.md), or [Podman and Docker desktops](sandbox/container.en.md).

The [Juice Shop demo](media/juice-shop-demo.mp4) uses Firefox in a **Debian 13 guest**, displayed in Oracle VirtualBox. RPA Sandbox connects to that guest through VirtualBox's VNC endpoint. Juice Shop runs in the local lab and is reachable from the guest.

- Start the VM and its VNC server. Enter the host and port as seen from the machine running the RPA Sandbox extension or MCP. With a remote VS Code workspace, that machine can differ from your desktop.
- In the guest, set the display to **1920 × 1080** at **100%** scaling. Set the recorder's **Display Scale** to **1.0**. Keep the guest window positions and browser zoom consistent with the recording.
- Open the target application and dismiss first-run, translation, or password-manager overlays before recording a form. An overlay can move controls or intercept clicks. The Juice Shop **Open login** example launches Firefox with GNOME's **Run Command** shortcut.
- Use the password for the VNC connection when configuring the target. The workflow requests application credentials separately.

## 2. Set up the VS Code extension

1. Install the VSIX using **Extensions → Install from VSIX…**. Open a trusted workspace, select **RPA Sandbox** in the Activity Bar, and open **Setup**.
2. Choose **Create Python Environment** to create or reuse the workspace's `.venv` and prepare OCR. Use **Select Python Interpreter** if you already have a Python 3.10+ environment.
3. Choose **Install Required Python Packages** for the web viewer and Robot Framework. Use **Install OCR Packages** to repair OCR or choose its backend. CUDA OCR falls back to CPU if memory is exhausted. The first OCR run can download model files.
4. Choose **Choose Recordings Folder**. Select `examples/juice-shop` to use the supplied collection. Choose **Configure VNC Target**, enter host and port, and provide the password or press Enter for a server without one.
5. Run **Check Environment and VNC**. Open **How to Use** to revisit the in-extension walkthrough.

![RPA Sandbox Setup, Collections, and AI Agent views in VS Code](media/vscode-sidebar.png)

On **macOS 13+**, install Xcode Command Line Tools before starting MCP. The server compiles the native Apple Vision helper on first use. On Apple Silicon, the helper runs as ARM64. Use `--ocr-host-info` for the languages available on the current macOS version.

## 3. Capture a workflow

1. In the sidebar, choose **Create Recording**. Enter a descriptive title, purpose, target app and prerequisites. Select a collection if you want to group it with other workflows. Create a new group from **Collections → Create Collection**.
2. Choose **Start Recording** in the editor. The noVNC web toolbar opens. Perform one coherent step and keep the window layout stable.
3. For credentials, focus the input field and select **Start Credential Input** in the web toolbar. Name the variable, type the value in the guest, and end protected input before moving on. The recording stores the variable reference.
4. Use **Drag OCR Region** to mark text that identifies the expected state, such as the form label or a signed-in indicator. Test the region while its text is visible. If the app uses an on-screen keyboard, mark its region and configure the replay pause as needed.
5. Return to the VS Code editor and choose **Stop and Save**. The recording folder contains the generated Python replay, its Robot suite, `events.jsonl`, and `meta.json`. Expand the collection to open the Robot suite. Its `Metadata    Title` and `Metadata    Description` are used in the collection list.

## 4. Use the desktop Recorder GUI

In the RPA Sandbox sidebar, select **Open Recorder GUI**. The host running the extension needs a graphical display and Tkinter. For a direct launch on Debian, install Tk and run `python3 sample-rpa/gui_recorder-v7.py --gui --base-dir sample-rpa` using the selected Python environment.

![Recorder GUI with the Juice Shop submission recording selected and empty runtime input controls](media/recorder-gui.png)

| Area | What to do |
|---|---|
| **Target VNC Server** | Set host, port, password, display scale, replay speed, and OCR retry count. Local x11vnc auto-start is off by default. |
| **Replay Script (.py)** | Choose an existing replay from the list or browse to it. Review the title, prerequisites, and credential fields. |
| **Script Metadata & Index** | Add a title, description, application, tags, and prerequisites. Use the Robot suite metadata for the title shown under VS Code Collections. |
| **Script Variables** | Provide the values required for this replay. Passwords are masked in the GUI. |
| **Start Recording**, **Stop Recording**, and **Connect Screen** | Start or stop capture. Open the noVNC viewer to interact with the guest and mark OCR or credential regions. |
| **Replay Selected** and **Logs** | Run the selected replay, monitor status, and inspect OCR or connection failures. Enable **Open Screen on Replay** to watch it. |

## 5. Replay with Robot or MCP

Use **AI Agent → Browse Robot Pipelines** to inspect a pipeline and **Recent Runs** to review success, failure, or skipped stages. For MCP, use an MCPB-compatible client or the VS Code MCP provider. Select the same Python environment and recordings folder.

For the Juice Shop demo, the pipeline opens the login page, OCR-checks the form, fills the runtime email and password, presses **Enter** once, then checks **Account → Logout** with OCR. The [example instructions](../examples/juice-shop/README.md) list the recorded stages and runtime inputs.

- For recurring use, select **Set Workflow Input** to store required values in VS Code and restart the connection. For a single MCP run, the agent can use `runtime_values`. The MCP host may log ordinary tool arguments. The agent must obtain explicit permission before sending a secret that way.
- If a stage fails, read the stage name and OCR region, then inspect the live screen. A successful submit action only confirms that RPA sent the action. Confirm the signed-in state separately before deciding whether to retry.
- To repair a recording, review the failed stage, capture a replacement, and approve the replacement in MCP. Resume at the failed stage after confirming the current screen. If the run opened windows or tabs, decide whether to close them after reviewing the result.

## Demo on Debian 13 and VirtualBox VNC

[![Watch the Juice Shop login demo in a Debian 13 VirtualBox guest](media/juice-shop-demo.jpg)](media/juice-shop-demo.mp4)

[Watch the demo (MP4, 2:38)](media/juice-shop-demo.mp4) · [Detailed English guide](guide.en.md) · [한국어 상세 가이드](guide.ko.md)

The demo uses VS Code and MCP to replay a saved Juice Shop workflow against Firefox in a **Debian 13 VirtualBox guest**, connected through **VirtualBox VNC**. Around **0:40**, replay fills the form but leaves it open, demonstrating the original submit issue. Around **2:00**, replay starts from the guest desktop and opens Firefox. Around **2:21**, the updated flow submits from the password field, and around **2:30** the **Account → Logout** menu confirms sign-in. The published clip masks account fields and omits the chat panel and audio.

## AltoroJ banking demo

An agent reads balances and fills a transfer form in the customer UI. After review, the collection verifies the receipt with OCR and reconciles the debit and credit IDs. [Run the example](../examples/altoroj/README.md) · [Watch the transfer](media/altoroj-collection.mp4)
