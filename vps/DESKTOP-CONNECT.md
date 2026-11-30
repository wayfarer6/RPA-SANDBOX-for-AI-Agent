# Connect an AI app to RPA Sandbox Desktop

[한국어](DESKTOP-CONNECT.ko.md)

You can get started without npm or the Codex CLI. RPA Sandbox manages recordings and the sandbox; the connected AI app can discover a workflow or request a replay. The right connection depends on **where the AI app sends its MCP requests**.

| Where you work | Choose |
| --- | --- |
| RPA Sandbox and an AI app with local MCP support run on the same computer | **Local connection** |
| Your other device or self-hosted AI server can join your Tailscale network | **Tailscale remote connection** |
| You want to add a server under **Plugins → Add custom MCP server** in regular ChatGPT | **Check the ChatGPT requirements** below |

## 1. Set up RPA Sandbox Desktop

1. Follow the [desktop app installation guide](../docs/desktop-app.en.md) and open **Welcome**.
2. Select your workspace and connect to the sandbox you want to use. Under **Collections**, check that an approved example or existing recording appears.
3. You can inspect the workflow in **Recordings** or the **Web UI** before connecting an AI app.

![RPA Sandbox Desktop Welcome window and connection tabs](../docs/media/desktop-welcome.png)

## 2. Local connection

Use this option with **an AI app that can run a local MCP server**. You do not need Tailscale.

1. In RPA Sandbox Welcome, choose **MCP Server → Start Server**.
2. Choose **Copy MCP Client JSON**. Paste it into the local MCP settings or configuration supported by your AI app. If your client instead supports installing an MCPB file, you can use the [existing MCPB bundle](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/tag/v0.5.34). Pick one method.
3. If you used the desktop app's connection settings, leave Welcome open and its MCP server running while you test.

The desktop connection uses local **stdio**. The JSON and MCPB are not something to paste into the remote URL field in regular ChatGPT.

## 3. Tailscale remote connection

An operator first uses the [VPS gateway Quick Start](README.md) to prepare a private HTTPS MCP endpoint and a read-only token. Day-to-day users only need the following steps in their apps:

1. Tell the operator which desktop recordings and environment you need. A desktop recordings folder does not sync to the VPS gateway automatically. Export only the reviewed collection and import it into the approved remote environment.
2. In an AI app that supports **custom Streamable HTTP MCP** and can reach your tailnet, add a server. Use the supplied `https://…ts.net:port/mcp/environment` and its bearer token. Put the token only in the app's private credential field.
3. Choose **Test connection** or inspect the tool list. If requests run on an application server, that **server**, not just your laptop, must be able to reach the tailnet.

We [verified tool discovery from a Mac Codex engine](TAILNET-TEST.md) over this path. The existing **Start Server** button in RPA Sandbox Desktop does not create this HTTPS endpoint by itself.

## Can I use regular ChatGPT's custom MCP screen?

Not by entering a local MCPB or tailnet-only address. **A window on your Mac does not mean the MCP request runs on your Mac.** You need an account and workspace that support [custom MCP connections](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt), a reachable public HTTPS endpoint or supported [Secure MCP Tunnel](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels), and compatible authentication.

OpenAI currently documents registration on **ChatGPT web**. The standalone desktop app UI was not verified. Once an operator prepares those, use **Plugins → Add custom MCP server** on a supported ChatGPT surface, enter the endpoint or Tunnel and authentication, and verify discovery. See [OpenAI's setup guide](https://developers.openai.com/api/docs/guides/custom-mcp-server).

**RPA Sandbox's current gateway uses a fixed bearer token; ChatGPT-compatible OAuth and end-to-end registration were not implemented or verified.** This is a useful GUI-only path once those pieces are ready, not a one-click ChatGPT integration in the current release. Do not disable authentication or publish your personal workspace to work around setup.

## First test: list, don't replay

Ask the connected AI:

> Use only RPA Sandbox MCP's `rpa_list_workflows` to list recordings. Do not replay anything.

An empty list still proves the connection if the tool call succeeded. If you share screenshots, capture server registration, the discovered tools, and the test result. Redact tokens, the actual hostname and personal filenames.
