# Workspace container sandbox

[한국어](workspace.ko.md) · [Desktop app](../desktop-app.en.md) · [VS Code Quick Start](../quick-start-vsix.en.md) · [User guide](../guide.en.md)

Use the VSIX Welcome walkthrough to select a workspace and start an Ubuntu XFCE desktop with Docker or Podman. The desktop app, VSIX, and MCP share that workspace's container settings. Once the 1920×1080 Ubuntu XFCE desktop is ready, its VNC endpoint is connected automatically.

![Earlier VS Code Welcome example showing the Docker sandbox startup result](../media/vscode/vscode-sandbox-docker.png)

## Prerequisites

- Open the workspace in VS Code. Prepare Python with **Create Python Environment** or **Select Python Interpreter**.
- Install Docker with Docker Compose, or Podman with a Compose provider, and start the engine.
- On Windows, use Docker Desktop's WSL 2 **Linux containers** environment. The sandbox runs Ubuntu Linux even when its host is Windows.
- If the current user can access the engine, VS Code and RPA Sandbox do not need to run as Administrator. The app invokes the current user's `docker compose` or `podman compose` without requesting elevation. Prepare the engine and WSL installation separately. [Docker's Windows permission requirements](https://docs.docker.com/desktop/setup/install/windows-permission-requirements/)

## Start from Welcome

1. Open Welcome with **RPA Sandbox → How to Use**.
2. Select **Start a workspace sandbox container**.
3. Select **Start Workspace Container**, then choose `docker` or `podman`. If multiple workspaces are open, choose the folder to use.
4. The first run builds the image. Follow progress in the **RPA Sandbox Containers** output and the workspace's `sandbox/` logs.
5. When the ready notification appears, select **Open Web Console / Replay** to view the VNC desktop. Choose a recordings folder and replay a collection's workflows.
6. Use **Workspace Container Status** to inspect the container and **Stop Workspace Container** to stop it. Guest home files remain available after restarting.

![Earlier VS Code screenshot showing Docker container running status](../media/vscode/vscode-sandbox-status.png)

## Workspace files

| Location | Contents |
| --- | --- |
| `config/sandbox.json` | Engine, graphics mode, lifecycle state, and VNC endpoint |
| `config/desktop.json` | Desktop app connection settings |
| `.vscode/settings.json` | VNC host and port saved when starting from VSIX |
| `sandbox/` | Compose configuration, build recipes, and engine logs |
| `sandbox/volumes/<engine>/<mode>/home/` | Guest home preserved across restarts |

The VSIX start button uses CPU mode. The desktop app and MCP also offer Mesa and NVIDIA modes for suitable environments. Stop the running container before changing engine or graphics mode.

## Control through MCP

Set `RPA_WORKSPACE` in the MCP host to the absolute workspace path. Also set `RPA_RECORDINGS_DIR` for recording discovery and replay.

| Tool | Action |
| --- | --- |
| `rpa_sandbox_status` | Inspect the current workspace's container |
| `rpa_sandbox_start` | Create or start the container and connect its VNC target |
| `rpa_sandbox_stop` | Stop the container while preserving its guest home |

Example start arguments: `{"engine":"docker","mode":"cpu"}`. Then use `rpa_read_screen` or replay a saved workflow. This feature creates, starts, and stops containers.
