# Multiple agents and workspaces

In personal workspace mode, VSIX and desktop clients connect to one local MCP broker. For separate UUID/token sandboxes, use the [isolated sandbox guide](isolated-sandboxes.en.md). Each connection has its own workspace grants and default selection. The broker routes requests to separate workspace workers for recording, replay and containers. One shared OCR service owns the models and serializes inference.

```mermaid
flowchart LR
    A[Agent A] --> M[Shared MCP broker]
    B[Agent B] --> M
    V[VS Code] --> M
    D[Desktop app] --> M
    M --> WA[Workspace A worker]
    M --> WB[Workspace B worker]
    WA --> CA[Container A]
    WB --> CB[Container B]
    WA --> O[Shared OCR service]
    WB --> O
```

## VS Code Welcome

Open **Sandboxes → Workspace Connections**, then **Add Workspace Folder**. Each card provides **Select workspace**, **Set up environment**, and **Start container**. There is one MCP definition per VS Code window. Reconnect MCP after changing folders or connection settings. UI selection controls setup and container actions only; it does not change an agent connection's attached workspace.

![Earlier VS Code multi-workspace UI](../media/vscode/vscode-multi-workspace.png)

## MCP agents

Use `rpa_workspace_list` to obtain permitted IDs and `rpa_workspace_attach` to select a connection default. Every existing tool also accepts `workspace_id`; agents sharing one connection should specify it on each call. `rpa_workspace_status` reports worker and shared OCR status. `rpa_workspace_detach` clears only the default selection.

`rpa_workspace_create` creates a new child folder under host-configured `RPA_WORKSPACE_ROOT`, or the initial workspace's `agents/` directory. It does not claim an existing unregistered folder. Add created folders to the host catalog/VS Code/desktop registry to use them after reconnecting. Other connections do not automatically inherit these grants.

Hosts may pass `RPA_WORKSPACES` as a JSON array:

```json
[{"path":"/absolute/a","recordings":"/absolute/a/recordings","python":"/path/to/python","env":{"RPA_VNC_HOST":"127.0.0.1","RPA_VNC_PORT":"5900"}}]
```

Provide credentials and runtime inputs separately in each entry's environment. Legacy `RPA_WORKSPACE` and `RPA_RECORDINGS_DIR` settings remain supported as a single workspace.

## Desktop Welcome

Register folders from **Settings & Diagnostics → General → Workspace folder → Browse…** and switch using the workspace list. In personal mode, one local stdio server under **Agent Connection → On this computer** serves all registered folders. You can switch while the gateway runs; close the local recorder first. Reconnect clients after registering a new folder to receive the updated catalog.

![Earlier desktop workspace selection screen](../media/desktop/desktop-multi-workspace.png)

![Earlier shared desktop MCP server screen](../media/desktop/desktop-shared-mcp.png)

## Concurrency and validation

Two independent MCP clients connect to the same broker and run actual RPA in separate containers: Apple search on the left and Orange search on the right. Both replay processes were active when this screenshot was captured, and both subsequently passed.

![Actual concurrent agent execution](../media/multiview/multi-agent-running.png)

![Both agent executions passed](../media/multiview/multi-agent-completed.png)


Different workspaces execute in parallel. Calls to the same workspace are serialized and another connection's replay is rejected during recording. Container mutations also have a workspace lock. OCR clients with the same code/device configuration share a service, with models cached per language/device; inference is serialized.

Linux QA replayed Search Apple and Search Orange in two Docker containers with approximately 20.94 seconds of overlapping execution, both exit 0. Paddle was loaded only in the OCR service, not the broker or workspace workers. Recording in A blocked a second connection's replay in A while B replay still passed.
