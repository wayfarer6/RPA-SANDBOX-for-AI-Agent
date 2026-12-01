# RPA Sandbox Desktop: your first recording

You don't need an AI account, an MCP server, or VS Code to try desktop recording.

![Quick Start in the desktop app](media/desktop-quick-start.png)

## 1. Set up a desktop

Open **RPA Sandbox → Home → Quick Start**. Check **Workspace** so you know where the app will save recordings. Choose one path:

- **Create an Ubuntu Sandbox:** Start Docker Desktop or Podman Desktop on your computer, select it in Quick Start, then click **Set Up Sandbox**. The first setup prepares the recording tools and Ubuntu desktop. Keep the app open while it works.
- **Connect an Existing Desktop:** Enter the VNC host and port supplied by your VM or desktop administrator. Enter a VNC password only if needed. Click **Save and Test**, then **Prepare Recording Tools** if the tools are not ready. The connection test checks that a VNC server responded; opening the desktop also checks authentication. The VNC password is kept for this app session, not saved in workspace settings.

If something fails, open **Settings & Diagnostics → Diagnostics → Run Checks**. The check reports the saved desktop address, container engine, and environment setup separately. It won't start a container or change your settings.

## 2. Record something small

1. In **Quick Start**, click **Open Desktop** or **Record a Workflow**. In the recorder, start recording.
2. Open a blank text editor in the sandbox and type a short line such as `Hello from RPA Sandbox`. Avoid passwords and personal information in your first recording.
3. Stop the recording and give it a recognizable name. In the web UI, select the saved recording and click **Replay**. Reset the desktop to the same starting screen first and watch for the same result.

## 3. Find or share your work

- **Workflows:** Create or select a collection and use **Add Workflows…**. **Remove from Collection** only removes membership. You can add an icon or export the collection as a ZIP.
- **Run History:** Use **Manual** or **Agents** to find replays. Runs without recorded executor metadata are **Unknown**.
- **Agent Connection:** Optional. Use **On this computer** or **Connect by URL** only when you want an AI app to control the workspace. A successful local URL check does not prove the external app can reach the server.

[Desktop and Multi-View guide](guide.en.md) · [한국어](quick-start-desktop.ko.md)
