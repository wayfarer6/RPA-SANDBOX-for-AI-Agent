# Quick start: RPA Sandbox in VS Code

Record and replay a sentence in a blank text editor inside a test desktop. You do not need an AI account, website, or credentials for this exercise.

[한국어](quick-start-vsix.ko.md) · [Full illustrated guide](guide.en.md)

## 1. Install and set up one workspace

1. Install **RPA Sandbox** from the [VS Code Marketplace](https://marketplace.visualstudio.com/items?itemName=wayfarer6.rpa-sandbox), or use **Extensions → Install from VSIX…** with the [release package](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/latest). Open a trusted folder you control, then click the **RPA Sandbox** monitor icon in the Activity Bar.
2. In **Setup & Diagnostics**, run **Create Python Environment**, then **Install Required Python Packages**. Windows uses Python 3.13 (64-bit); on macOS and Linux, use Python 3.10 or newer. On macOS, install the Xcode Command Line Tools for the Apple Vision helper. Setup and the first OCR run may take time to download packages or models.
3. If the workspace does not have a `sample-rpa` directory, create a folder for your recordings and select it with **Choose Recordings Folder**.

The guide uses the updated sidebar. If your installed version still has **Setup** or **AI Agent**, use the Command Palette (**Ctrl+Shift+P** on Windows/Linux, **Cmd+Shift+P** on macOS) and search for the command names below. The **Run History** UI requires the updated extension build.

## 2. Choose your desktop

| If you… | Do this |
|---|---|
| Want a fresh Ubuntu test desktop | Start Docker or Podman with a Compose provider, then run **Start Workspace Container**. Wait for the first build to finish. The command saves the workspace's VNC target automatically. |
| Already have a test VM or desktop that supports VNC | Start its VNC server, then use **Configure VNC Target**. Enter its host, port, and password if needed. Leave the password blank only if none is required. |

Run **Check Environment and VNC**. If it cannot see the target, check that the container or VNC server is running and that the host and port are correct. Keep the guest at **1920 × 1080** with **100% display scaling** and the recorder’s **Display Scale** at **1.0**.

## 3. Record and replay

1. Use **Open Web Console / Replay** to open a blank document in the guest’s text editor, then use **Close Web Session**. From the **Sandboxes** menu, choose **Create Recording**, name it **Type a test sentence**, and choose **Start Recording**. If the viewer does not open automatically, use **Open noVNC in Browser** in the recording editor.
2. Record yourself typing **RPA Sandbox test** into an empty document in a text editor inside the test desktop. Choose **Stop and Save** when finished. Do not type real passwords into this practice recording.
3. Open **Open Web Console / Replay** after the recording stops. If the recording session is still open, use **Close Web Session** first. In the guest, open a fresh blank document in the same editor with the same layout. Select the saved recording and start replay. Confirm that the sentence appears in the guest.
4. In **Run History → Manual Runs**, look for the execution from the extension’s replay console. Expand it to see the recorded stage result. Runs from older versions without an executor can appear as **Unknown**; commands run directly in a terminal are not added to this view.

![Updated RPA Sandbox sidebar with sample manual and agent runs](media/vscode-run-history.png)

## Next steps

- **Collections** keeps related recordings together.
- In **Sandboxes**, use **Choose Desktops for Multi-View** to open multiple prepared desktops. Previews are view-only until you select **Focus & control**.
- To use an AI agent, open **Open AI Agent Guide** from the **Run History** menu or the Command Palette. MCP is optional for recording and manual replay.
- Use **Stop Workspace Container** if you started a workspace container and are done with the exercise. Its guest home and recordings stay in your workspace.
