# RPA Sandbox Desktop: your first recording

You don't need an AI account, an MCP server, or VS Code to try desktop recording.

![Quick Start in the desktop app](media/desktop-quick-start.png)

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
