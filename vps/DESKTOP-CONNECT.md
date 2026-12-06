# Connect an AI app to RPA Sandbox Desktop

[한국어](DESKTOP-CONNECT.ko.md)

You can get started without npm or the Codex CLI. RPA Sandbox manages recordings and the sandbox; the connected AI app can discover a workflow or request a replay. Keep the existing **local stdio** connection by default. Use **private HTTPS over Tailscale** only when you need a remote connection. Set up just one of these options per client.

| Where you work | Choose |
| --- | --- |
| RPA Sandbox and an AI app with local MCP support run on the same computer | **Local connection (stdio, default)** |
| Your other device or self-hosted AI server can join your Tailscale network | **Tailscale remote connection (Streamable HTTP, optional)** |

## 1. Set up RPA Sandbox Desktop

1. Follow the [desktop app installation guide](../docs/desktop-app.en.md) and open **Welcome**.
2. Select your workspace and connect to the sandbox you want to use. Under **Workflows**, check that an approved example or existing recording appears.
3. You can inspect the workflow in **Recordings** or the **Web UI** before connecting an AI app.

![RPA Sandbox Desktop Welcome window and connection tabs](../docs/media/desktop/desktop-welcome.png)

## 2. Local connection: stdio (default)

Use this option with **an AI app that can run a local MCP server**. You do not need Tailscale.

1. In RPA Sandbox Welcome, choose **MCP Server → Start Server**.
2. Choose **Copy MCP Client JSON**. Paste it into the local MCP settings or configuration supported by your AI app. If your client instead supports installing an MCPB file, you can use the [existing MCPB bundle](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/tag/v0.5.34). Pick one method.
3. If you used the desktop app's connection settings, leave Welcome open and its MCP server running while you test.

The desktop connection uses local **stdio**. No server URL, bearer token, or network port is needed.

## 3. Tailscale remote connection: Streamable HTTP (optional)

If your app asks for a server URL, on macOS or Linux choose **MCP Server → Connect by URL → Start HTTP**. Select **Check locally**, then copy the URL and token separately. Discovery-only is the default and the listener initially stays on your own computer. Restarting HTTP rotates the token.

![Actual Mac RPA Sandbox settings after listing seven tools over HTTP](media/desktop-http-mac.png)

This capture is from a Mac development build. It rejected unauthenticated requests and listed seven tools; no workflow ran. Your client must be able to reach the address and accept bearer authentication.

Use Tailscale only from outside this computer. Proxy the desktop listener port with **Tailscale Serve**. Enter the exact HTTPS origin printed by Serve into **Tailscale HTTPS address**, and restart HTTP. For a long-running service or for remote gateway use on Windows, see the [separate VPS gateway](README.md).

1. Tell the operator which desktop recordings and environment you need. A desktop recordings folder does not sync to the VPS gateway automatically. Export only the reviewed collection and import it into the approved remote environment.
2. In an AI app that supports **custom Streamable HTTP MCP** and can reach your tailnet, add a server. Use the supplied `https://host.example-tailnet.ts.net:8443/mcp/default` and its bearer token. Put the token only in the app's private credential field.
3. Choose **Test connection** or inspect the tool list. If requests run on an application server, that **server**, not just your laptop, must be able to reach the tailnet.

We [verified tool discovery from a Mac Codex engine](TAILNET-TEST.md) over this path. **Start HTTP** alone does not create a remote HTTPS endpoint; Serve is configured separately. The Mac GUI capture verifies loopback discovery only.

## First test: list, don't replay

Ask the connected AI:

> Use only RPA Sandbox MCP's `rpa_list_workflows` to list recordings. Do not replay anything.

An empty list still proves the connection if the tool call succeeded. If you share screenshots, capture server registration, the discovered tools, and the test result. Redact tokens, the actual hostname and personal filenames.

**Validation scope:** Authenticated tool discovery was verified over Mac loopback HTTP and private Tailscale HTTPS on the home server. Rakazo and ChatGPT app registration and tool calls are not yet verified.
