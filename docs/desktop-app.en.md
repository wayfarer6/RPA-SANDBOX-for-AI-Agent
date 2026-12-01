# RPA Sandbox desktop app


On Windows, setup automatically finds **Python 3.13 (64-bit)** and uses only the workspace `.venv` interpreter. An incompatible existing `.venv` is backed up before replacement. [Download the Python installer (.exe)](https://www.python.org/ftp/python/3.13.16/python-3.13.16-amd64.exe) with pip and Tcl/Tk enabled. In VS Code, use **Setup → Create Python Environment**; a global interpreter cannot replace the workspace interpreter on Windows.

[Start a workspace container from VSIX Welcome](sandbox/workspace.en.md)
[한국어](desktop-app.ko.md) · [Recorder GUI](recorder-gui.en.md) · [noVNC RPA Toolbar](toolbar.en.md)

The desktop app configures a workspace, recording collections, a VNC target, and the local MCP server in one window. **Open Web UI** opens the VNC guest screen and RPA Toolbar together in a browser. These screenshots were captured from the Linux `desktop-v0.1.2` AppImage.

![Full RPA Sandbox Welcome window with Environment, Recordings, Collections, MCP Server, and View Sandbox tabs](media/desktop-welcome.png)

## Install and start

Download the MSI, AppImage, or DMG for your platform from the [desktop app release](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/tag/desktop-v0.1.5). On Linux, install Python with Tkinter and venv, then start the AppImage:

```sh
chmod +x RPA-Sandbox-linux-x86_64.AppImage
./RPA-Sandbox-linux-x86_64.AppImage
```

1. In **Environment**, choose a workspace and select **Set Up Environment**. The app installs Python packages in that workspace's `.venv` and prepares OCR. Select the checkbox if you also want the Ubuntu GUI container.
2. In **Recordings**, enter the recordings folder and VNC host and port, then select **Save Settings**. Enter the VNC password for the current app session. **Open Recorder GUI** opens the Tkinter recorder; **Open Web UI** opens the browser view.
3. In **Workflows**, import or export collection ZIP files. The screenshot below shows the eight recordings from the bundled Juice Shop collection.
4. In **Agent Connection**, select **Start Server**, then copy the connection settings with **Copy Codex Configuration** or **Copy MCP Client JSON**. Keep the app open and the server running while an MCP client connects.
5. In **View Sandbox**, select Docker or Podman and a CPU or GPU mode to start or stop the Ubuntu XFCE VNC desktop. To use an external VM, enter its VNC endpoint in Recordings.

![Collections tab of the Welcome window showing eight Juice Shop recordings](media/desktop-collections.png)

## Full noVNC window and sidebar

**Open Web UI** shows the VNC guest on the left and **RPA Toolbar** on the right. In this screenshot, Firefox in the guest shows Juice Shop Orange search results while the sidebar has `Juice Shop | Search Orange` selected.

![Full browser window with the Juice Shop VNC screen on the left and replay script, runtime input, and metadata controls in the RPA Toolbar on the right](media/desktop-novnc-full.png)

- **Screen** connects the guest display. You can record pointer and keyboard actions on that display.
- In **Replay Script (.py)**, choose a recording, fill any required runtime inputs, and select **Replay Selected .py**. Pause, Resume, and Stop control an active replay.
- **Script Info & Index** shows the title, description, target app, and preconditions, and lets you save metadata.
- During recording, define credentials as variables and add OCR regions to verify replay results. See the [noVNC RPA Toolbar guide](toolbar.en.md) for the controls.

## Replay a sample collection over VNC

Import the bundled `juice-shop.zip` with **Collections → Import ZIP**. Set the VNC guest to **1920×1080 at 100% scaling** and make Juice Shop reachable from the guest. Supply the URL that works **inside the VNC guest** as the sample's runtime input.

In the Linux check, the MCP server packaged with the AppImage ran **Dismiss welcome dialog**, **Search Apple**, and **Search Orange** in order. All three returned exit code 0; the guest display showed the search results and OCR checks passed. The login and registration samples require additional runtime inputs and account details.

## Connect a VNC sandbox

The app reads the screen and sends pointer and keyboard input through a VNC endpoint. A hypervisor exposing VNC can therefore provide a Windows, Linux, or macOS guest as the working sandbox. Recordings and replays need the expected display resolution and layout. See the [README diagram](../README.md#use-a-vnc-virtual-machine-as-a-sandbox).
