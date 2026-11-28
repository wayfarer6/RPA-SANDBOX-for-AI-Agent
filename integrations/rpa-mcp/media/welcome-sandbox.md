# Workspaces and Ubuntu desktops

[Add Workspace Folder](command:rpaSandbox.addWorkspace) · [Workspace Connections](command:rpaSandbox.workspaceConnections)

Add each agent’s folder from Welcome. In Workspace Connections, select a workspace, set up its environment, or start its container directly from its card. Selecting a workspace changes only this VS Code window’s setup controls; each agent chooses its own workspace through MCP.

1. Open the workspace folder that will own the sandbox. Create/select its Python environment in Setup.
2. Start your Docker or Podman engine. On Linux, use the current user's configured engine; the extension does not run sudo.
3. Select **Start Workspace Container** and choose **docker** or **podman**. The first run builds Ubuntu XFCE with Firefox; allow time for package downloads.
4. Wait for the 1920 × 1080 VNC desktop to become ready. The extension saves its VNC target for this workspace automatically.
5. Open **Web Console / Replay** to view the guest. Use **Workspace Container Status** to inspect the container, or **Stop Workspace Container** to stop it while keeping its home directory.

Configuration, build logs and the persistent guest home are stored under this workspace's `config/` and `sandbox/`. Docker Compose or a Podman Compose provider must already be available. This feature manages containers, not virtual machines.

## Multiple agents and workspaces

Open multiple folders in the VS Code workspace and prepare each folder's Python environment. **Workspace Connections** lists every registered folder, interpreter and VNC target. VS Code exposes one RPA Sandbox MCP connection for all of them.

Agents call `rpa_workspace_list`, then `rpa_workspace_attach` to select a workspace for their session. When agents share a connection, include `workspace_id` in every workflow or container tool call. Different workspace workers can replay concurrently while one shared OCR service keeps the models loaded. Agents attached to the same workspace share that container and its recording lock.
