# RPA Sandbox Desktop: your first recording

> **Windows x64 / Linux x86_64 (Electron):** Get the [Desktop 0.1.19 installers](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/tag/desktop-v0.1.19). No separate Python or Tkinter installation is required. For macOS, use the existing desktop instructions below.

### Your first recording in Electron

1. On Windows, install the MSI and open **RPA Sandbox Desktop** from Start. On Linux, make the AppImage executable, then launch it. If a Linux host policy blocks startup, it needs to allow Chromium user namespaces for this application. Do not disable Chromium sandboxing.
2. Under **Sandboxes**, choose your running Docker or Podman engine and use **Start Sandbox… → Open Managed Desktop**. For an existing VNC desktop, use **Add Desktop…** to save the address, then **Check Connection → Open Desktop…**.
3. Select **Record Managed Desktop** or **Record Desktop…**, then **Start Recording → Stop & Review → Save Workflow**. Select the saved workflow to replay it on the same desktop.
4. To access older recordings, choose their existing folder under **Settings & Diagnostics → Open Recordings Folder…**. On Windows the two apps install side by side; keep the older app until you've confirmed you can open your recordings.

**Local HTTP MCP:** Start the local listener in **MCP Connection** and leave the optional Tailscale field blank. The app making the MCP requests must run on the same computer as RPA Sandbox. As in the [same-Mac OpenBot example](integrations/openbot/openbot-local.en.md), use the displayed `http://127.0.0.1:8787/mcp/default` address (or your chosen port) and paste the copied `Bearer …` value into the Authorization field. An agent running in the cloud or on another computer cannot reach this address. For access from another device, configure a separate HTTPS route such as Tailscale Serve.

On Windows the listener shares the chosen recordings folder for discovery. To enable replay and screen tools, explicitly opt in and select a saved VNC desktop or a running managed sandbox. Windows HTTP does not provision per-agent sandboxes. Input-only recordings work without OCR; OCR checkpoints still require a compatible OCR environment. If replacing an earlier build of the same Windows version, uninstall that application first, without deleting your recordings folder.

### macOS and older desktop builds

You don't need an AI account, an MCP server, or VS Code to try desktop recording.

![Quick Start in the desktop app](media/desktop/desktop-quick-start.png)

## 1. Set up a desktop

Open **RPA Sandbox → Home → Quick Start**. Check **Workspace** so you know where the app will save recordings. Choose one path:

- **Create an Ubuntu Sandbox:** Start Docker Desktop or Podman Desktop on your computer, select it in Quick Start, then click **Set Up Sandbox**. The first setup prepares the recording tools and Ubuntu desktop. Keep the app open while it works.
- **Connect an Existing Desktop:** Enter the VNC host and port supplied by your VM or desktop administrator. Enter a VNC password only if needed. Click **Save and Test**, then **Prepare Recording Tools** if the tools are not ready. The connection test checks that a VNC server responded; opening the desktop also checks authentication. The VNC password is kept for this app session, not saved in workspace settings.

If something fails, open **Settings & Diagnostics → Diagnostics → Run Checks**. The check reports the saved desktop address, container engine, and environment setup separately. It won't start a container or change your settings.

## 2. Record something small

1. In **Quick Start**, choose **Open Desktop** and prepare a blank document in the guest. Use a 1920×1080 desktop with 100% guest scaling and recorder Scale 1.0.
2. Choose **Record a Workflow** and then **Start Recording**. In the noVNC guest, type `Hello from RPA Sandbox`. Avoid passwords and personal information. Use **Stop Rec** in the browser sidebar or **Stop Recording** in the recorder to save.
3. Restore a blank document in the same editor. Under **Saved workflow** in the noVNC sidebar, choose the recording and press **Run Workflow**. Check that the sentence appears exactly once.

## 3. Find or share your work

- **Workflows:** Create or select a collection and use **Add Workflows…**. **Remove from Collection** only removes membership. You can add an icon or export the collection as a ZIP.
- **Run History:** Use **Manual** or **Agents** to find replays. Runs without recorded executor metadata are **Unknown**.
- **Agent Connection:** Optional. Use **On this computer** or **Connect by URL** only when you want an AI app to control the workspace. A successful local URL check does not prove the external app can reach the server.

[Desktop app guide](desktop-app.en.md) · [Multi-View](guide.en.md#multi-view) · [한국어](quick-start-desktop.ko.md)
