# RPA Sandbox desktop app

> **Windows and Linux from 0.1.19:** The Electron installers bundle Python. See [Electron setup and recording migration](quick-start-desktop.en.md#your-first-recording-in-electron). The earlier desktop instructions below apply to macOS and previous releases.

[Quick Start](quick-start-desktop.en.md) · [Platform setup](quickstart.en.md) · [한국어](desktop-app.ko.md)

The desktop app works on its own. Use [VS Code Quick Start](quick-start-vsix.en.md) if you installed the extension instead. The current desktop app uses its own recorder and noVNC browser; **Recorder Studio** inside VS Code is a separate entry point.

## Install and start

Download the macOS DMG from [Desktop 0.1.19](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/tag/desktop-v0.1.19). See [platform setup](quickstart.en.md) for the Python and Tk requirements of macOS and legacy builds. For current Windows and Linux packages, use the [Electron quick start](quick-start-desktop.en.md).

1. Open **Home → Quick Start** and choose **Create an Ubuntu Sandbox** or **Connect an Existing Desktop**. The [first-recording guide](quick-start-desktop.en.md) walks through both.
2. Use **Settings & Diagnostics → General** to choose the workspace and recordings folder. Select **Set Up Environment** when needed. The app prepares Python packages under that workspace’s `.venv`. For an existing desktop, enter the VNC details under **Advanced** and choose **Save and Test**. The password is for the current session; the test checks connectivity, and opening the screen checks authentication.
3. **Sandboxes** shows the selected workspace desktop. Pick Docker or Podman and the supported graphics mode for a managed Ubuntu sandbox. **Open Desktop** opens noVNC; **Open 2x2 Multi-View** shows running desktops and starts with view-only previews.
4. In **Workflows**, use **New Collection** or **Import ZIP**. **Export ZIP** shares the selected collection. **Run History** shows recent runs; filter by **Manual**, **Agents**, or **Unknown**.

For setup problems, run **Settings & Diagnostics → Diagnostics → Run Checks**. These checks do not start containers or change settings.

## Connect an AI client (optional)

- **Agent Connection → On this computer** exposes local stdio without publishing a network endpoint. Choose **Start Server**, then **Copy Codex Configuration** or **Copy MCP Client JSON**. Keep the app and server open, and check that the client can list tools.
- **Agent Connection → Connect by URL** starts a separate authenticated Streamable HTTP service. Use **Start HTTP**, **Check Locally**, **Copy URL**, and **Copy HTTP Token**. Leave **Allow approved replay and screen access** off for a first discovery check. A local check does not prove access from the client’s machine. Stop local stdio before starting HTTP.
- See [same-Mac OpenBot setup](integrations/openbot/openbot-local.en.md) for loopback HTTP and the [self-hosted VPS guide](../vps/README.md) for deployment separate from the desktop app. Use [private sandboxes](sandbox/isolated-sandboxes.en.md) for per-agent UUID/token access.

## Full noVNC window and sidebar

**Open Desktop** or **Settings & Diagnostics → Advanced → Open Web UI** shows the VNC guest on the left and **RPA Toolbar** on the right. In this earlier Linux AppImage screenshot, Firefox in the guest shows Juice Shop Orange search results while the sidebar has `Juice Shop | Search Orange` selected.

![Full browser window with the Juice Shop VNC screen on the left and replay script, runtime input, and metadata controls in the RPA Toolbar on the right](media/desktop/desktop-novnc-full.png)

- **Screen** connects the guest display. You can record pointer and keyboard actions on that display.
- Under **Saved workflow**, choose a recording, fill **Workflow inputs**, and select **Run Workflow**. Restore the starting screen first. Pause, Resume, and Stop control an active replay.
- **Script Info & Index** shows the title, description, target app, and preconditions, and lets you save metadata.
- During recording, define credentials as variables and add OCR regions to verify replay results. See the [noVNC RPA Toolbar guide](toolbar.en.md) for the controls.

## Replay a sample collection over VNC

Import the bundled `juice-shop.zip` with **Workflows → Import ZIP**. Set the VNC guest to **1920×1080 at 100% scaling** and make Juice Shop reachable from the guest. Supply the URL that works **inside the VNC guest** as the sample's runtime input.

In an earlier Linux AppImage check, the MCP server packaged with the AppImage ran **Dismiss welcome dialog**, **Search Apple**, and **Search Orange** in order. All three returned exit code 0; the guest display showed the search results and OCR checks passed. The login and registration samples require additional runtime inputs and account details.

## Connect a VNC sandbox

The app reads the screen and sends pointer and keyboard input through a VNC endpoint. A hypervisor exposing VNC can therefore provide a Windows, Linux, or macOS guest as the working sandbox. Recordings and replays need the expected display resolution and layout. See the [README diagram](../README.md#use-a-vnc-virtual-machine-as-a-sandbox).
