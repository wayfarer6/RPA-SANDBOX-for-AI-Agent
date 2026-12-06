# RPA Sandbox user guide


On Windows, setup automatically finds **Python 3.13 (64-bit)** and uses only the workspace `.venv` interpreter. An incompatible existing `.venv` is backed up before replacement. [Download the Python installer (.exe)](https://www.python.org/ftp/python/3.13.16/python-3.13.16-amd64.exe) with pip and Tcl/Tk enabled. In VS Code, use **Setup & Diagnostics → Create Python Environment**; a global interpreter cannot replace the workspace interpreter on Windows.

Windows MCP also requires an absolute `RPA_WORKSPACE` (the bundle Workspace setting). Startup finds Python 3.13, backs up incompatible environments, installs workspace dependencies, and runs only `.venv/Scripts/python.exe`. Setup output is saved in `config/python-setup.log`.

[Start a workspace container from VSIX Welcome](sandbox/workspace.en.md)
[Using the noVNC RPA Toolbar](toolbar.en.md) · [Recorder Studio in VS Code](#recorder-studio)

[한국어](guide.ko.md) · [Project README](../README.md)

Use this guide to set up a VNC target, record with the VS Code extension or the **Recorder GUI**, and replay a verified Robot workflow.

For a two-desktop banking scenario, see the [AI agent banking demo](examples/banking-agents.en.md). Windows hosts can use the [VirtualBox and free VNC setup guide](sandbox/windows-virtualbox-vnc.en.md), which also covers Windows guest licensing.

[Watch the walkthrough with Korean and English captions · 1:09](media/sandbox/robot-vnc-setup.mp4)

## Full noVNC recordings

Each recording shows the full guest pane and RPA Toolbar with Korean and English captions. Identifying details are masked in the public copies.

| Scenario | Full recording | What to watch for |
| --- | --- | --- |
| KeePassXC | [▶ 0:25](https://cdn.jsdelivr.net/gh/wayfarer6/RPA-SANDBOX-for-AI-Agent@7130f3976220e2e5b844069d430dfb38776e0102/docs/media/passkey-full.mp4) · [MP4](media/passkeys/passkey-full.mp4) | Confirm the site in KeePassXC, authenticate with the saved passkey, and verify the signed-in page. |
| AltoroJ | [▶ 1:22](https://cdn.jsdelivr.net/gh/wayfarer6/RPA-SANDBOX-for-AI-Agent@7130f3976220e2e5b844069d430dfb38776e0102/docs/media/altoroj-full.mp4) · [MP4](media/altoroj/altoroj-full.mp4) | Sign in with coordinate clicks, check balances, transfer $1.00 from Checking to Savings, and reconcile the receipt and ledger. |
| Juice Shop | [▶ 0:30](https://cdn.jsdelivr.net/gh/wayfarer6/RPA-SANDBOX-for-AI-Agent@7130f3976220e2e5b844069d430dfb38776e0102/docs/media/juice-shop-full.mp4) · [MP4](media/juice-shop/juice-shop-full.mp4) | Start at the login form and verify the account email and Logout in the account menu. |

## 1. Prepare the target desktop

For a new installation, follow [UTM or VirtualBox setup](sandbox/vm.en.md), [guest auto-login and power settings](sandbox/guest.en.md), or [Podman and Docker desktops](sandbox/container.en.md).

The [Juice Shop demo](media/juice-shop/juice-shop-demo.mp4) uses Firefox in a **Debian 13 guest**, displayed in Oracle VirtualBox. RPA Sandbox connects to that guest through VirtualBox's VNC endpoint. Juice Shop runs in the local lab and is reachable from the guest.

- Start the VM and its VNC server. Enter the host and port as seen from the machine running the RPA Sandbox extension or MCP. With a remote VS Code workspace, that machine can differ from your desktop.
- In the guest, set the display to **1920 × 1080** at **100%** scaling. Set the recorder's **Display Scale** to **1.0**. Keep the guest window positions and browser zoom consistent with the recording.
- Open the target application and dismiss first-run, translation, or password-manager overlays before recording a form. An overlay can move controls or intercept clicks. The Juice Shop **Open login** example launches Firefox with GNOME's **Run Command** shortcut.
- Use the password for the VNC connection when configuring the target. The workflow requests application credentials separately.

## 2. Set up the VS Code extension

1. Install the VSIX using **Extensions → Install from VSIX…**. Open a trusted workspace, select **RPA Sandbox** in the Activity Bar, and open **Setup & Diagnostics**.
2. Choose **Create Python Environment** to create or reuse the workspace's `.venv` and prepare OCR. Use **Select Python Interpreter** if you already have a Python 3.10+ environment.
3. Choose **Install Required Python Packages** for the web viewer and Robot Framework. Use **Install OCR Packages** to repair OCR or choose its backend. CUDA OCR falls back to CPU if memory is exhausted. The first OCR run can download model files.
4. Choose **Choose Recordings Folder**. Select `examples/juice-shop` to use the supplied collection. Choose **Configure VNC Target**, enter host and port, and provide the password or press Enter for a server without one.
5. Run **Check Environment and VNC**. Open **How to Use** to revisit the in-extension walkthrough.

![RPA Sandbox sidebar showing Sandboxes, Run History, Collections and Setup & Diagnostics](media/vscode-run-history.png)

On **macOS 13+**, install Xcode Command Line Tools before starting MCP. The server compiles the native Apple Vision helper on first use. On Apple Silicon, the helper runs as ARM64. Use `--ocr-host-info` for the languages available on the current macOS version.

<a id="multi-view"></a>

## View multiple desktops in a 2×2 grid

The older Windows 11 screenshots illustrate genuine interactions with five Podman CPU containers. Their menu placement can differ from the current commands below. Multi-View displays up to four registered VNC desktops per page. Start each desktop before opening the viewer; use different VNC targets for independent desktops.

### Desktop app

New here? Follow the [Desktop Quick Start](quick-start-desktop.en.md) to record and replay your first workflow.

1. Open **Settings & Diagnostics → General → Workspace folder → Browse…** and select a workspace. Selected folders remain in the registered list.
2. Run **Set Up Environment** for the first workspace.
3. Open **Sandboxes** and select the workspace under **Active Desktop**. Each entry shows its name, host, port, and status.
4. Choose **Container engine** and **Graphics**, then click **Start Sandbox** to prepare the managed Ubuntu XFCE desktop.
5. **Open Desktop** opens the selected desktop. **Open 2x2 Multi-View** opens the registered desktops together.

Use **Sandboxes → Open 2x2 Multi-View**. For setup errors, open **Settings & Diagnostics → Diagnostics** and run a read-only check. Use **Workflows** to add, edit, delete, import, or customize collections. Changing collection membership does not delete a recording.

To prepare additional workspaces without reinstalling Python packages and OCR models:

1. Under **Settings & Diagnostics → General → Workspace folder → Browse…**, select or create another folder, such as `C:\Users\USER\RPA-Sandbox-2`.
2. Click **Reuse Ready Environment…** and select the first workspace whose environment is **Ready**.
3. Confirm that the shared environment is Ready, then select **Sandboxes → Podman Desktop → CPU → Start Sandbox**.
4. Repeat for the third and fourth workspaces, then click **Open 2x2 Multi-View**.

Only the Python environment and OCR models are shared. Recordings, containers, and desktop files remain separate. Keep the original workspace's `.venv` in place. Each container still uses its own CPU and memory. Switching workspaces leaves other recorder windows open; **Stop** stops only the selected workspace's container.

Check **Connected** on each tile and the different target names and ports. `5 desktops` is the total registered count; `Page 1 of 2` is the current page.

![Four independent VNC desktops connected on the first page](media/multiview-four-desktops.png)

### VS Code extension

1. Add the required folders to the VS Code workspace using **RPA Sandbox → Workspace Connections → Add Workspace Folder**.
2. Prepare each folder's Python environment and VNC target. Start its container if applicable.
3. In **Sandboxes**, use the grid button (**Choose Desktops for Multi-View**) to pick running targets. Use **Open 2x2 Multi-View** in the Command Palette to open the existing view.
4. **Open Web UI** on a Workspace Connections card opens the viewer focused on that desktop.

![Earlier VS Code sidebar layout illustrating the Open 2x2 Multi-View command](media/multiview/multiview-vsix-menu.png)

The Desktop app uses its registered folders; the extension uses folders in the VS Code workspace. Add all the folders you want to view in the entry point you use.

### Control a desktop and change pages

The grid previews are view-only. Clicking a tile selects it; that click is not forwarded to the guest application.

1. Click **Focus & control** on tile #2. When **Control enabled** appears, open **Home** in the guest desktop to use the file manager.

![Second desktop focused with its Home file manager open](media/multiview/multiview-focus-control.png)

2. Click **Back to 2×2** at the top right. Focus #3 to open and type in a terminal, then focus #4 to open Firefox. Each desktop keeps its own application state: Juice Shop in #1, a file manager in #2, a terminal in #3, and Firefox in #4.

![Four desktops retaining independent applications and input](media/multiview/multiview-independent-input.png)

3. Click **Next** at the bottom to reach `Page 2 of 2`. Confirm that #5 is **Connected**, then click **Focus & control** to interact with it. Return with **Back to 2×2**, then click **Previous** to revisit the first four desktops. **Refresh** reloads the registered list.

![Fifth desktop connected on the second page with Previous navigation](media/multiview/multiview-second-page.png)

Changing pages disconnects off-page VNC previews. It does not stop containers or active recordings and replays.

Connection, focus, independent input, and page navigation were checked by clicking the actual Windows UI. macOS automated package checks passed; these screenshots do not represent a macOS GUI test.

### Understand status labels

| Label | Meaning |
| --- | --- |
| `Connected` | VNC is connected; this does not imply that automation is running. |
| `Control enabled` | The focused desktop accepts mouse and keyboard input. |
| `Connecting` | The VNC connection is being established. |
| `Password required` / `Needs credentials` | VNC credentials are needed. |
| `Authentication failed` | VNC authentication failed. |
| `Disconnected` / `Unavailable` | The desktop is not connected. |

When a recorder control connection is available, the viewer also shows **Idle**, **Recording**, **Replaying**, **Replay paused**, or **OCR needs intervention**. An OCR mismatch requests intervention; an unchanged screen while CPU OCR runs does not by itself indicate a stalled replay. **Pause**, **Resume**, and **Stop replay** appear as appropriate for the focused recorder. **Open toolbar** opens its noVNC toolbar.

## 3. Capture in the noVNC browser recorder

1. In the sidebar, choose **Create Recording**. Enter a descriptive title, purpose, target app and prerequisites. Select a collection if you want to group it with other workflows. Create a new group from **Collections → Create Collection**.
2. Choose **Start Recording** in the editor. The noVNC web toolbar opens. Perform one coherent step and keep the window layout stable.
3. For credentials, focus the input field and select **Start Credential Input** in the web toolbar. Name the variable, type the value in the guest, and end protected input before moving on. The recording stores the variable reference.
4. Use **Drag OCR Region** to mark text that identifies the expected state, such as the form label or a signed-in indicator. Test the region while its text is visible. If the app uses an on-screen keyboard, mark its region and configure the replay pause as needed.
5. Return to the VS Code editor and choose **Stop and Save**. The recording folder contains the generated Python replay, its Robot suite, `events.jsonl`, and `meta.json`. Expand the collection to open the Robot suite. Its `Metadata    Title` and `Metadata    Description` are used in the collection list.

<a id="recorder-studio"></a>

## 4. Recorder Studio in VS Code

![Recorder Studio focused on a live Podman desktop with control enabled](media/recorder-studio-focus.jpg)

In a trusted local VS Code window, run **RPA Sandbox: Open Recorder Studio** from the Command Palette, or open it for a running agent sandbox from **Sandboxes**. It uses Integrated Browser and the workspace Python environment with noVNC. Tkinter is not required. If Integrated Browser is unavailable, use **Create Recording**.

1. Use **Focus** to enlarge one desktop or choose **Full Screen**. The desktop is still read-only.
2. Choose **Take Over** to enable input. This also blocks agent input on a local agent-owned sandbox; on an ordinary VNC workspace, it controls only this viewer. Leaving full screen does not return control. Use **Return Control** explicitly.
3. Choose **Start Recording**. Use **Protected Input** for secrets and **Screen Checkpoint** to select an OCR region.
4. Choose **Stop & Review**, inspect the draft, optionally select a collection, and click **Save Workflow**. Saving does not run the workflow. When the desktop is focused, connected and controllable, use **Test Replay… → Open Replay Console**. Open the link and select **Saved workflow → Run Workflow**. Restore the starting screen before running.

The **Files** panel is available in the [noVNC browser sidebar for supported managed targets](toolbar.en.md#files-in-rpa-exchange), not in the embedded Studio. The [legacy Tkinter recorder instructions](recorder-gui.en.md) remain available for existing workflows.

## 5. Replay with Robot or MCP

Use **Browse Robot Pipelines** from the **Run History** menu to inspect a pipeline. Expand a run in **Run History** to review success, failure, or skipped stages. For MCP, use an MCPB-compatible client or the VS Code local stdio MCP provider. For a network service, see the [self-hosted MCP guide](../vps/README.md). Select the same Python environment and recordings folder.

For the Juice Shop demo, the pipeline opens the login page, OCR-checks the form, fills the runtime email and password, presses **Enter** once, then checks **Account → Logout** with OCR. The [example instructions](../examples/juice-shop/README.md) list the recorded stages and runtime inputs.

- For recurring use, select **Set Workflow Input** to store required values in VS Code and restart the connection. For a single MCP run, the agent can use `runtime_values`. The MCP host may log ordinary tool arguments. The agent must obtain explicit permission before sending a secret that way.
- If a stage fails, read the stage name and OCR region, then inspect the live screen. A successful submit action only confirms that RPA sent the action. Confirm the signed-in state separately before deciding whether to retry.
- To repair a recording, review the failed stage, capture a replacement, and approve the replacement in MCP. Resume at the failed stage after confirming the current screen. If the run opened windows or tabs, decide whether to close them after reviewing the result.

## Demo on Debian 13 and VirtualBox VNC

[![Watch the Juice Shop login demo in a Debian 13 VirtualBox guest](media/juice-shop-demo.jpg)](media/juice-shop/juice-shop-demo.mp4)

[Watch the demo (MP4, 2:38)](media/juice-shop/juice-shop-demo.mp4) · [Detailed English guide](guide.en.md) · [한국어 상세 가이드](guide.ko.md)

The demo uses VS Code and MCP to replay a saved Juice Shop workflow against Firefox in a **Debian 13 VirtualBox guest**, connected through **VirtualBox VNC**. Around **0:40**, replay fills the form but leaves it open, demonstrating the original submit issue. Around **2:00**, replay starts from the guest desktop and opens Firefox. Around **2:21**, the updated flow submits from the password field, and around **2:30** the **Account → Logout** menu confirms sign-in. The published clip masks account fields and omits the chat panel and audio.

## AltoroJ banking demo

An agent reads balances and fills a transfer form in the customer UI. After review, the collection verifies the receipt with OCR and reconciles the debit and credit IDs. [Run the example](../examples/altoroj/README.md) · [Watch the transfer](media/altoroj/altoroj-collection.mp4)
