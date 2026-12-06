# Quick start: RPA Sandbox in VS Code

Record one line in a blank text editor inside a test desktop, then replay it. No AI account, MCP server, website, or app password is needed.

[한국어](quick-start-vsix.ko.md) · [Illustrated guide](guide.en.md)

## 1. Install and prepare a workspace

1. Install **RPA Sandbox** from the [VS Code Marketplace](https://marketplace.visualstudio.com/items?itemName=wayfarer6.rpa-sandbox), or download the [VSIX 0.5.46](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/download/v0.5.46/rpa-sandbox.vsix) and select **Extensions → Install from VSIX…**. Open a trusted local folder you control, then click the **RPA Sandbox** monitor icon in the Activity Bar.
2. Under **Setup & Diagnostics**, choose **Create Python Environment**, then **Install Required Python Packages** for noVNC and Robot Framework. Windows uses Python 3.13 (64-bit); Linux and macOS use Python 3.10 or newer. On macOS, install the Xcode Command Line Tools for Apple Vision OCR. Setup may download dependencies or models.
3. Use **Choose Recordings Folder** to select a folder you control if the workspace has no `sample-rpa` folder.

If the monitor icon is hidden, select **RPA Sandbox** from the Activity Bar’s **…** menu. Can't find a command? Search its name in the Command Palette (**Ctrl+Shift+P** on Windows/Linux or **Cmd+Shift+P** on macOS). Some older releases show **Setup** or **AI Agent** instead of the sidebar names used here.

## 2. Start or connect a desktop

| If you… | Do this |
|---|---|
| Want a fresh Ubuntu test desktop | Start Docker or Podman with a Compose provider. Choose **Start Workspace Container**, then the engine. On Windows, use the engine's Linux containers environment. The first build can take several minutes; the extension saves the VNC target when ready. |
| Already have a test desktop with VNC | Start its VNC server and run **Configure VNC Target**. Enter the host, port, and VNC password if required. |

Run **Check Environment and VNC**. Use **1920 × 1080**, **100%** guest display scaling, and recorder **Display Scale 1.0**. On connection failure, check that the target is running and that its host and port are reachable from the machine running the extension.

## 3. Record in Recorder Studio

1. Search **RPA Sandbox: Open Recorder Studio** in the Command Palette. If asked, choose the workflow library for this exercise. Wait for the desktop to connect, select **Focus** on its tile, then **Take Over** to enable input.
2. Open a blank document in the guest text editor before you record. Select **Start Recording**, click in the document, and type **RPA Sandbox test**.
3. Select **Stop & Review**. Name it **Type a test sentence**, optionally select a collection, and choose **Save Workflow**. Saving exports Python and Robot files without replaying them.
4. Use **Return Control** when you finish operating the focused desktop. **Focus** and **Full Screen** only change the view. If you disconnect while recording, look under **Review Drafts** after reconnecting.

Recorder Studio needs a trusted local VS Code window with **Integrated Browser** and the Python environment's noVNC dependencies. It does not need Tkinter. If Integrated Browser is unavailable, choose **Sandboxes → … → Create Recording** instead: open the blank editor in the guest, start capture in the recording editor, type the sentence in the noVNC browser, then select **Stop and Save** back in VS Code. Close that session with **Close Web Session** before replaying.

![Recorder Studio focused on a live Podman desktop with control enabled](media/recorder-studio-focus.jpg)

## 4. Replay and verify

1. Select **Take Over** again if you returned control. Restore the **same editor and an empty document** before replay. In Studio, select **Test Replay… → Open Replay Console**, then open the resulting link. Without Studio, use **Open Web Console / Replay** instead.
2. In the noVNC browser sidebar, select your recording under **Saved workflow** and press **Run Workflow**. Use **Screen** to see the guest if the pane is not already connected. Check that the sentence appears exactly once; **Workflow completed** shows that the recorded inputs finished, not by itself that the app did what you intended.
3. Under **Run History → Manual Runs**, find the extension console run. Terminal runs are not added here. If you opened the console from Studio, choose **Close Console Session** in Studio before recording again. Use **Return Control** when done.

## What to try next

- **Collections** groups recordings. **Sandboxes → Choose Desktops for Multi-View** opens a separate 2×2 viewer. Its **Focus & control** sends input; in Recorder Studio the separate **Take Over** button is required.
- The **Files** panel lives in the noVNC browser sidebar for [supported managed targets](toolbar.en.md#files-in-rpa-exchange). It is not in embedded Recorder Studio.
- For optional automation, search for **Open AI Agent Guide**. The VSIX supplies a local stdio MCP provider; a [self-hosted MCP server](../vps/README.md) is a separate setup.
- Use **Stop Workspace Container** when done. This stops the container and keeps its guest home and recordings.
