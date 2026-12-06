# Connect OpenBot and RPA Sandbox on one Mac (no Tailscale)

[한국어](openbot-local.ko.md) · [Desktop installation](../../desktop-app.en.md)

Run OpenBot Desktop and RPA Sandbox Desktop **on the same Mac**. You do not need Tailscale, a VPS, or a public URL. In OpenBot, use the server and agent running on this Mac rather than a remote or joined server. Here, `127.0.0.1` means the computer making the MCP request.

## Important: assign each agent its own Vault UUID and token

In OpenBot's **Saved items → API keys**, create two entries for each sandbox and assign each entry only to its intended agent, not **All agents**.

| Agent | UUID entry | Token entry |
| --- | --- | --- |
| Atlas | `RPA_SANDBOX_ID_ATLAS` | `RPA_SANDBOX_TOKEN_ATLAS` |
| Sage | `RPA_SANDBOX_ID_SAGE` | `RPA_SANDBOX_TOKEN_SAGE` |

Agents must use only their own pair, never shared names or another agent's entries. If either entry is missing or authentication fails, ask the operator rather than allocating a replacement or overwriting entries. OpenBot's Vault warns that agents may run under the same system user. Separate names and assignments prevent accidental crossover but do not guarantee API-key file isolation in that setup. Use separate host instances or system accounts for mutually untrusted agents.

This applies to [UUID/token isolated mode](../../sandbox/isolated-sandboxes.en.md), not to the personal workspace discovery example below. Choose the profile before starting the server.

## 1. Start the local RPA Sandbox HTTP server

1. Open RPA Sandbox and select the workspace with the workflows you want to list.
2. Open **Agent Connection → Connect by URL**. For this personal workspace discovery check, leave **Private sandboxes for agents (UUID + token)** off. Under **Advanced URL Options**, keep **Local HTTP port** at `8787` and leave **Tailscale HTTPS address (optional)** blank.
3. Click **Start HTTP → Check Locally**. Keep **Allow approved replay and screen access** off for this discovery-only test.
4. Use **Copy URL** and **Copy HTTP Token**. Leave the window open so the server stays running.

## 2. Add the MCP server in OpenBot Desktop

1. Go to **Marketplace → Apps → Add custom** and add an MCP server by URL. If OpenBot asks for a transport, choose **Streamable HTTP**.
2. Enter `RPA-Sandbox` as the name and paste the copied URL (for example, `http://127.0.0.1:8787/mcp/default` in personal mode). If using isolated mode instead, keep its copied route and use the sandbox’s UUID/token separately in protected tool calls.
3. Under **Headers**, use `Authorization` as the header name and `Bearer <token>` as the value. For a single-line field, use `Authorization: Bearer <token>`. Replace the entire placeholder with the copied token and leave one space after `Bearer`. Never paste the token into the server URL or the agent chat.
4. Save, click **Test connection**, and enable the connection for the local agent you want to test.

![Earlier OpenBot Desktop capture showing the enabled local RPA Sandbox MCP server, its loopback URL, and the Test connection button.](../../media/integrations/openbot-local-mcp-macos.png)

## 3. Verify a real tool call in a new chat

```text
Call rpa_list_workflows once using the connected RPA Sandbox MCP server.
On success, report the workflow count and names. On failure, report the error.
Do not run workflows or control the screen.
```

A successful connection test is not the same as a successful agent tool call. Check the tool activity in the chat. A successful call can return an empty list.

- **401 Unauthorized:** Copy the current token from RPA Sandbox and check the header for typos or spaces. Restarting the HTTP server generates a new token.
- **Connection refused:** Confirm that RPA Sandbox is running on port `8787` and OpenBot is using the local Mac server.
- **Test connection passes but the agent cannot call the tool:** Check that the MCP connection is enabled and available to that agent, then try again in a new chat.

**Recorded validation:** The earlier same-Mac setup used OpenBot Desktop 0.81.2 and RPA Sandbox Desktop 0.1.12 on macOS. This guide covers local connectivity and discovery, not remote deployments or workflow replay.

For live viewing in the embedded browser on a self-hosted OpenBot, see [SSH viewer setup](../../openbot-ssh-viewer.en.md).
