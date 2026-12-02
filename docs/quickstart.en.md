# Quick Start (English)

[Desktop first recording](quick-start-desktop.en.md) · [VS Code first recording](quick-start-vsix.en.md) · [Self-hosted MCP](../vps/README.md)

## Windows

1. Install [Python 3.13 64-bit](https://www.python.org/ftp/python/3.13.16/python-3.13.16-amd64.exe), including pip. Install Tcl/Tk for the current standalone Desktop or the legacy Recorder GUI; VS Code Recorder Studio does not use it.
2. Install the [Microsoft Visual C++ x64 Redistributable](https://aka.ms/vs/17/release/vc_redist.x64.exe). Its installer may request elevation.
3. Choose a workspace in the product you use.

| Product | Start here |
|---|---|
| Desktop | Install MSI → launch → choose Workspace → Set Up Environment |
| VSIX | Install VSIX → open a folder → RPA Sandbox → Setup & Diagnostics → Create Python Environment |
| MCP | Set the bundle Python launcher path and absolute Workspace path → connect MCP |

Windows setup discovers Python 3.13 and uses only the workspace `.venv/Scripts/python.exe`. Incompatible environments are backed up before replacement. MCP requires `RPA_WORKSPACE` and writes setup output to `config/python-setup.log`. Desktop setup logs are in `config/setup.log`.

Historical note: desktop-v0.1.3 / VSIX 0.5.23 / MCP 0.1.26 did not include automatic migration. For those versions, close the app, back up the existing `.venv`, run `py -3.13 -m venv .venv` in the workspace, and retry setup.

## macOS

Prepare [Homebrew](https://brew.sh/) and install Python. Keep the Python and Tkinter versions matched if you use the standalone Desktop or the legacy Recorder GUI ([Homebrew formula](https://formulae.brew.sh/formula/python-tk@3.13)).

```sh
brew install python@3.13
xcode-select --install
# Standalone Desktop or legacy Recorder GUI only:
brew install python-tk@3.13
python3.13 -c "import tkinter; print(tkinter.TkVersion)"
```

Skip reinstalling Xcode Command Line Tools if already installed. OCR uses Apple Vision.

- **Desktop:** Copy the app from the DMG to Applications → launch → choose Workspace → Set Up Environment.
- **VSIX:** Open a folder → Setup & Diagnostics → Select Python Interpreter (`python3.13`) → Create Python Environment → Install Required Python Packages. Find the interpreter with `command -v python3.13`.
- **MCP:** Select `.venv/bin/python` with the required packages and the recordings directory. Set `RPA_WORKSPACE` for container management.

If an existing release cannot find Homebrew Python, launch it explicitly:

```sh
RPA_DESKTOP_PYTHON="$(brew --prefix python@3.13)/bin/python3.13" "/Applications/RPA Sandbox.app/Contents/MacOS/rpa-sandbox"
```

## Linux

On Ubuntu / Debian / Linux Mint:

```sh
sudo apt update
sudo apt install python3 python3-venv
# Standalone Desktop or legacy Recorder GUI only:
sudo apt install python3-tk
python3 -c "import tkinter; print(tkinter.TkVersion)"
chmod +x RPA-Sandbox-linux-x86_64.AppImage
./RPA-Sandbox-linux-x86_64.AppImage
```

- **Desktop:** Launch the AppImage → choose Workspace → Set Up Environment.
- **VSIX:** Open a folder → Setup & Diagnostics → Create Python Environment → Install Required Python Packages.
- **MCP:** Select `.venv/bin/python` with PaddleOCR/PaddlePaddle and other required packages, plus the recordings directory. Set `RPA_WORKSPACE` for container management.

After installing OS packages, run the app and Compose as your current user. Use Python 3.10–3.13.

## VNC and containers

For an existing VNC target, enter its host, port and password, then check the connection. Example: `127.0.0.1:5901`. localhost refers to the computer running the app/MCP.

For containers, prepare Docker or Podman with Compose, then use desktop Sandbox Setup or the VS Code Welcome Start Workspace Container step. MCP exposes `rpa_sandbox_start`. The container runs Ubuntu GUI; connect to a VNC server or hypervisor VNC to control an external Windows desktop.
