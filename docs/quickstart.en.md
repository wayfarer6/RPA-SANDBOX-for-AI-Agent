# Choose an installation

[한국어](quickstart.ko.md) · [Documentation](README.md) · [Self-hosting](../vps/README.md)

## Which file do I need?

| Goal | Download | First step |
| --- | --- | --- |
| Record and replay in the desktop app | [Desktop 0.1.19](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/tag/desktop-v0.1.19) | [First desktop recording](quick-start-desktop.en.md) |
| Review recordings inside VS Code | [VSIX 0.5.46](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/download/v0.5.46/rpa-sandbox.vsix) | [VS Code setup](quick-start-vsix.en.md) |
| Say “Start recording” or “내가 만들께” in OpenBot | [RPA Recorder ZIP](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/download/v0.5.46/RPA-Recorder-OpenBot.zip) | [Set up the dedicated ACP agent](../integrations/openbot-recorder/README.md) |
| Let an AI agent find and run workflows | [MCPB 0.1.48](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/download/v0.5.46/rpa-sandbox.mcpb) | Install in a compatible host or [connect OpenBot over MCP](integrations/openbot/README.md) |

Choose one path to start. The dedicated recorder handles direct commands. In a general AI chat the model must choose to call the recording tool.

## Windows

- **Desktop** — The x64 MSI includes Python. Open **Sandboxes** to select a desktop. To reuse recordings from the older app, go to **Settings & Diagnostics → Open Recordings Folder…**.
- **VS Code and personal MCP** — Install 64-bit Python 3.13 with pip. If runtime DLLs are missing, install the [Visual C++ x64 Redistributable](https://aka.ms/vs/17/release/vc_redist.x64.exe). Give MCP an absolute workspace path. The first launch prepares the workspace Python environment.
- **OpenBot recorder** — Extract the entire ZIP to a permanent folder. Run `py -3.13 install.py` there. In **Add a custom ACP agent**, copy the two printed paths into Command and Arguments.

## macOS

Copy the desktop app from the DMG to Applications. For a Homebrew installation, use the commands below. Tk is only needed for the macOS desktop app or legacy GUI.

```sh
brew install python@3.13
command -v python3.13
# macOS desktop app or legacy GUI only
brew install python-tk@3.13
python3.13 -c "import tkinter; print(tkinter.TkVersion)"
```

For Apple Vision OCR, install Xcode Command Line Tools with `xcode-select --install` if missing. In VS Code, use **Select Python Interpreter** to select the path printed above.

## Linux

To launch the x86_64 desktop app, run these commands from the download folder. Python and Tk need no separate installation.

```sh
chmod +x RPA-Sandbox-linux-x86_64.AppImage
./RPA-Sandbox-linux-x86_64.AppImage
```

On Ubuntu or Debian, run `sudo apt install python3 python3-venv` for VS Code or Python agents. Only the legacy GUI needs `python3-tk`. Run the app and Compose as your regular user.

## Check the connection

1. Check the host, port and credentials of your VNC target. Loopback (`127.0.0.1`) refers to the machine running the app or agent. If you need a desktop, prepare Docker or Podman with Compose and choose **Start Sandbox…** in Desktop or **Start Workspace Container** in VS Code.
2. Set the guest to **1920 × 1080** at **100%** and recorder scale **1.0**. Try typing a test sentence into a blank editor. Keep passwords out of recorded keystrokes.
3. Stop and review the saved steps. For an MCP connection check, call only `rpa_list_workflows`. An empty list is normal for a new library. Get approval before replay.
