# Connect RPA Sandbox to Rakazo

[한국어](rakazo-integration.ko.md) · [Google homepage example](../examples/rakazo-google/README.md)

## Use an agent with fewer computer-use (CUA) calls

In a direct computer-use loop, an agent may need screenshots and input decisions as it works through a GUI. Here the agent selects a saved workflow and reviews the result, while RPA Sandbox handles the individual inputs and screen checks. This changes which steps need the model; it does not establish an exact call count.

Use a self-hosted Rakazo bot to find, inspect, and run saved RPA Sandbox workflows. Rakazo chooses the workflow and reads the result. RPA Sandbox sends the recorded input to an approved VNC desktop and checks what is visible with OCR.

```text
Rakazo bot → approved HTTPS MCP gateway → RPA Sandbox → dedicated VNC guest
```

Rakazo's own `/api/mcp` endpoint is for external clients that want to call Rakazo. To give a Rakazo bot RPA Sandbox tools, add an **outbound** MCP integration in Rakazo instead.

## 1. Choose the current connection method

For new installations, use **Local connection** or **Tailscale remote connection** in the [desktop GUI connection guide](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/blob/rpa-sandbox-for-vps/vps/DESKTOP-CONNECT.md). For a separate self-hosted app such as Rakazo, an operator can use the [VPS gateway](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/blob/rpa-sandbox-for-vps/vps/README.md) to prepare a private HTTPS address and a dedicated token. The previous Linux stdio installer branch is no longer the new-install path.

Open a browser inside a dedicated VNC guest and import the [Google recording](../examples/rakazo-google/README.md) into the approved environment. The gateway starts in discovery-only mode. Enable replay only for a dedicated test environment and set up OCR if the workflow requires it.

## 2. Register a remote server in Rakazo

Under **Connect apps → MCP server**, enter the Streamable HTTP URL and put the environment token in the private credential field. Test discovery first. The Rakazo application server must be able to reach the HTTPS endpoint. If private endpoints are blocked, check the operator's deployment policy rather than granting a global exception. [Rakazo MCP documentation](https://rakazo.com/docs/self-host-integrations/#mcp-servers)

## 3. Try it from the bot chat

First check discovery without opening a website:

> Use the RPA Sandbox MCP integration. List available workflows and inspect “Google | Open the public homepage”. Do not replay anything yet. Tell me the workflow ID and its starting conditions.

With Firefox or Chromium focused in the VNC guest, send:

> Use RPA Sandbox MCP to run only the inspected “Google | Open the public homepage” workflow. Verify the result from its tool response and report whether the home page was confirmed. Do not search, sign in, or click through a consent prompt or challenge. If verification fails, stop and report what failed.

For a successful run, look for the `rpa_replay_workflow` result with `exit_code: 0` and the message confirming the Google URL and search controls. Check the guest in its VNC viewer if you need visual confirmation. An MCP connection test alone does not verify the replay or the page.

## What RPA Sandbox adds

Use Rakazo's built-in computer for exploratory or one-off work. Use RPA Sandbox alongside it when a person has already worked out a repeatable process. A person can capture mouse and keyboard actions with the [noVNC recorder toolbar](toolbar.en.md), add OCR checkpoints, and export or share the recording as a collection. A bot can then choose an approved workflow and replay the same input instead of deciding what to click or type at every step. If a screen check fails, inspect the guest and repair the recording before retrying. This demo does not measure token, latency, or cost savings.

## 4. Reuse a desktop, or run without OCR

Register one MCP connection per environment: fix its VNC target, workspace and recordings directory. Reuse an existing dedicated VNC desktop when possible. Run non-GUI scripts in the existing Rakazo sandbox; use its computer tools for first-time exploration, and record and replay repeatable GUI work with RPA Sandbox. Do not give one live display to two active input sessions. An existing Rakazo display does not automatically become an RPA VNC endpoint.

With [v0.5.34 or later](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/tag/v0.5.34), try the explicitly reviewed [input-only recording](../examples/rakazo-google/2026-11-30-16-30-01) if OCR cannot run:

> Run only “Google | Send navigation keys (unverified)” using RPA Sandbox MCP with allow_unverified=true. Return the final screenshot only if I explicitly approve sharing the screen. Do not report the page as verified based on a zero exit code.

For an approved screenshot add `include_image: true`. Without a vision-capable model, have a person check the VNC screen. Existing OCR checkpoints are not silently bypassed. An OCR adapter and input-only unverified replay are separate paths.

[See the before-and-after VNC captures and verification scope.](../examples/rakazo-google/README.md#what-was-verified)

## Troubleshooting

- **Google did not pass its OCR check:** Look at the dedicated VNC guest. A consent page, CAPTCHA, sign-in screen, or browser in full-screen kiosk mode can prevent the expected text and address bar from being visible. Stop and inspect rather than treating the replay as successful.
