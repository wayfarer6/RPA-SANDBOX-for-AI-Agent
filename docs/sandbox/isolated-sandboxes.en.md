# Give each agent its own sandbox through one MCP server

[한국어](isolated-sandboxes.ko.md)

> **Important:** In a shared OpenBot Vault, assign both entries only to the intended agent. [See the Atlas and Sage example and security caveat](../integrations/openbot/openbot-local.en.md#important-assign-each-agent-its-own-vault-uuid-and-token).

**Isolated STDIO mode** lets one trusted macOS or Linux MCP server serve multiple agents. Each sandbox has its own UUID, container workspace, and recordings. There is no shared default sandbox. The packaged Docker service uses this mode. Desktop and MCPB personal connections can still use an explicitly configured, trusted VNC target and recordings directory.

## Configure the host

- **RPA Sandbox Desktop:** On macOS and Linux, **Agent Connection → Private sandboxes for agents (UUID + token)** is selected by default. Use **On this computer** for STDIO or **Connect by URL** for the authenticated local HTTP gateway. With the standard profile the local metadata root is `~/.rpa-sandbox/agent-sandboxes`.
- **MCPB:** Install the bundle, then select a new private folder under **Isolated sandbox directory (optional, macOS/Linux)**. Leave it unset only for a personal connection with its own explicitly configured VNC target and recordings directory.
- **Unpacked bundle or desktop app resources:** Set `RPA_ISOLATED_ROOT` to the absolute path of a dedicated private directory. Run `server/server.py` with the same Python environment the MCP host already uses. Set `RPA_ISOLATED_ENGINE` to `docker` (default) or `podman` before starting the server, and optionally adjust `RPA_ISOLATED_LIMIT` (default 8). The administrator selects the engine and enables supported graphics modes. Starts default to CPU. If the profile and host support GPU operation, an agent can request `mode: "mesa"` or `mode: "nvidia"` and a `device_id` reported by sandbox status.
- **Linux server/container:** Follow the [Compose instructions](../../integrations/rpa-mcp/container/README.md#give-each-agent-its-own-sandbox). Leave the port closed. Connect the same-host STDIO relay to an MCP app and grant it only to the intended agents. The [VPS deployment](../../vps/README.md) provides a separate authenticated Streamable HTTP profile. The optional [SSH viewer](../openbot-ssh-viewer.en.md) is for browser access, not MCP transport.

Start with a fresh directory that isn't accessible to other local users or mounted into guest desktops. For example, when configuring a local STDIO client to launch the unpacked bundle:

```sh
install -d -m 0700 "$HOME/rpa-sandbox/isolated"
export RPA_ISOLATED_ROOT="$HOME/rpa-sandbox/isolated"
exec /absolute/path/to/python /absolute/path/to/unpacked/bundle/server/server.py
```

## Provision once, then reconnect with the same pair

1. Check the agent's protected store for an existing sandbox. If the user wants a new one, call the existing `rpa_sandbox_start({"action":"allocate","agent_name":"<display name>"})`. This allocates the workspace but does not start a desktop. The owner can also provision it locally and pass the credentials to the intended agent.
2. Put **`sandbox_id`** and **`sandbox_token`** in that agent's protected credential store. MCP returns the token at allocation and does not map a client name or chat ID to a sandbox. Some hosts log tool arguments and results; use a client that can keep these values private per agent. Do not put the token in chat, prompts, shell history, screenshots, or Git. In a shared Vault, save the token as `RPA_SANDBOX_TOKEN_<AGENT_KEY>` and its UUID as `RPA_SANDBOX_ID_<AGENT_KEY>` (for example, `RPA_SANDBOX_TOKEN_SAGE` and `RPA_SANDBOX_ID_SAGE`). Use the same stable, host- or operator-assigned key, unique within that Vault; do not derive it from a display name. Read and write only your own pair. Never use unscoped keys or overwrite an existing entry. If the pair is incomplete or invalid, or the key or ownership is unclear, ask the operator before writing or allocating.
3. On this and later connections, pass the same pair to sandbox tools. The examples use placeholders:

   ```text
   rpa_sandbox_status({"sandbox_id":"<saved UUID>","sandbox_token":"<saved token>"})
   rpa_sandbox_start({"sandbox_id":"<saved UUID>","sandbox_token":"<saved token>"})
   rpa_list_workflows({"sandbox_id":"<saved UUID>","sandbox_token":"<saved token>"})
   ```

4. Use `rpa_sandbox_stop` with the pair to pause without deleting data. With explicit approval to permanently delete the sandbox, call `rpa_sandbox_remove` with the pair and `"confirm": true`. This invalidates the pair. If credentials are missing, check the protected store or consult the owner instead of allocating a replacement.

The agent name is a display label (1–80 characters), not a verified identity or a permission. You can supply an optional `sandbox_name` at allocation. The owner can distinguish sandboxes with their labels, UUIDs and UTC creation and last-use timestamps when available.

A UUID is an identifier, not proof of ownership. Each request must present the corresponding token; a token for a different UUID is denied. The server does not offer a list of other agents' workspaces. These controls isolate MCP tool routing and data, not the underlying host from a compromised privileged service. Do not expose a Docker-socket-backed MCP to untrusted clients. The isolated mode does not offer recording via a separate browser listener or credentials from the shared process environment.

## Create or inspect a sandbox as its local owner

- In **RPA Sandbox Desktop** on Mac or Linux, open **Sandboxes → Private Agent Sandboxes** to create a named sandbox, copy its full UUID, or deliberately reveal or copy its token. Its desktop is not started by creation, and tokens are not shown in the list.
- On a trusted, self-hosted VPS under the server's OS account, use `rpa-sandbox sandbox list`, `rpa-sandbox sandbox create Sage`, or `rpa-sandbox sandbox show YOUR_SANDBOX_UUID`. To permanently delete a sandbox, the owner uses `rpa-sandbox sandbox dispose YOUR_SANDBOX_UUID --confirm`. The default output excludes tokens. Only request `--include-token` on a private terminal when necessary. See the [VPS guide](../../vps/README.md) for profile selection and examples.

## Optional: create or inspect local sandboxes in VS Code

On the same Mac or Linux machine, as the account that runs MCP, open the RPA Sandbox sidebar and select **Sandboxes → Choose Local Isolated Sandbox Directory**. Pick the existing `RPA_ISOLATED_ROOT` directory (not its `sandboxes` subdirectory), or set `rpaSandbox.isolatedSandboxRoot` in User Settings.

- Select **+ Create Local Agent Sandbox**, enter a non-secret display name, and pick Docker or Podman. This allocates a workspace without starting its desktop. If it was set up for an agent, give only the intended agent access to the UUID and token through its protected credential store. The agent should reuse this pair rather than provision another sandbox.
- Each row shows the display name and first eight characters of the UUID. Hover to see the full UUID, or select **Copy Sandbox UUID**. The list refreshes while the panel is visible.
- From the row menu, select **Copy Sandbox Token…** or **Reveal Sandbox Token…**, then confirm. The reveal box starts masked; the eye button shows the plaintext. Do not reveal while sharing your screen or paste the token in chat. A copied token can be read by clipboard history or other apps.
- This is local owner-only management, not a remote connector. VS Code does not save the token in its settings or in the list. The sandbox directory's protected owner store is managed by the packaged Python server, not by VS Code. If an older sandbox has no recoverable owner token, continue using its original agent credential or ask the operator before creating a replacement.
