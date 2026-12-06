# Connect RPA Sandbox to Rakazo

[한국어](rakazo-integration.ko.md) · [Google homepage example](../../examples/rakazo-google/README.md)

## Use an agent with fewer computer-use (CUA) calls

In a direct computer-use loop, an agent may need screenshots and input decisions as it works through a GUI. Here the agent selects a saved workflow and reviews the result, while RPA Sandbox handles the individual inputs and screen checks. This changes which steps need the model; it does not establish an exact call count.

Use a self-hosted Rakazo bot to find, inspect, and run saved RPA Sandbox workflows. Rakazo chooses the workflow and reads the result. RPA Sandbox sends the recorded input to an approved VNC desktop and checks what is visible with OCR.

```text
Rakazo bot → administrator-allowlisted STDIO command → RPA Sandbox → dedicated VNC guest
```

Rakazo's own `/api/mcp` endpoint is for external clients that want to call Rakazo. To give a Rakazo bot RPA Sandbox tools, add an **outbound** MCP integration in Rakazo instead.

## 1. Use STDIO on a self-hosted Rakazo server

[Follow the full server-side Compose walkthrough, with copyable files and recorded terminal output.](../../examples/rakazo-stdio/README.md)

By default, Rakazo rejects MCP connector URLs that resolve to private addresses. HTTPS through Tailscale Serve does not change that. This example assumes **Rakazo and RPA Sandbox run on the same Linux host**. It does not automatically connect a separate Mac's RPA server.

1. Have the server operator provide a dedicated RPA Sandbox launcher to both the Rakazo API and worker, with `MCP_STDIO_ENABLED=true` on both.
2. Add only the launcher's absolute path to `MCP_STDIO_ALLOWED_COMMANDS`. Do not allowlist a general shell or interpreter, or grant private URL access to all users just for this integration.

From the Compose project directory, check that the dedicated launcher is executable inside both containers. The path below is from this example; it is not created automatically on a new install.

```sh
docker compose exec -T api test -x /rpa-bridge/rpa-mcp-relay
docker compose exec -T worker test -x /rpa-bridge/rpa-mcp-relay
```

## 2. Register it as a Rakazo administrator

A verified Rakazo admin opens **Connect apps → Manage MCP servers → Add server**, chooses **STDIO**, and enters the dedicated command the operator has allowlisted. Use **Test connection** to check discovery. To try replay, first import the [Google recording](../../examples/rakazo-google/README.md) into a dedicated VNC test environment and configure OCR as required. [Official Rakazo STDIO setup](https://rakazo.com/docs/self-host-integrations/#mcp-servers)

**Validation scope:** The historical test initialized MCP, listed tools, and replayed the recording through the dedicated launcher inside the Rakazo API container. It did not verify account-level registration or a bot chat call. The [two screenshots in the example](../../examples/rakazo-google/README.md#what-was-verified) show the VNC browser, not a server terminal.

## 3. Try it from the bot chat

First check discovery without opening a website:

> Use the RPA Sandbox MCP integration. List available workflows and inspect “Google | Open the public homepage”. Do not replay anything yet. Tell me the workflow ID and its starting conditions.

With Firefox or Chromium focused in the VNC guest, send:

> Use RPA Sandbox MCP to run only the inspected “Google | Open the public homepage” workflow. Verify the result from its tool response and report whether the home page was confirmed. Do not search, sign in, or click through a consent prompt or challenge. If verification fails, stop and report what failed.

For a successful run, look for the `rpa_replay_workflow` result with `exit_code: 0` and the message confirming the Google URL and search controls. Check the guest in its VNC viewer if you need visual confirmation. An MCP connection test alone does not verify the replay or the page.

## What RPA Sandbox adds

Use Rakazo's built-in computer for exploratory or one-off work. Use RPA Sandbox alongside it when a person has already worked out a repeatable process. A person can capture mouse and keyboard actions with the [noVNC recorder toolbar](../toolbar.en.md), add OCR checkpoints, and export or share the recording as a collection. A bot can then choose an approved workflow and replay the same input instead of deciding what to click or type at every step. If a screen check fails, inspect the guest and repair the recording before retrying. This demo does not measure token, latency, or cost savings.

## 4. Reuse a desktop, or run without OCR

Register one MCP connection per environment: fix its VNC target, workspace and recordings directory. Reuse an existing dedicated VNC desktop when possible. Run non-GUI scripts in the existing Rakazo sandbox; use its computer tools for first-time exploration, and record and replay repeatable GUI work with RPA Sandbox. Do not give one live display to two active input sessions. An existing Rakazo display does not automatically become an RPA VNC endpoint.

With [v0.5.34 or later](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/tag/v0.5.34), try the explicitly reviewed [input-only recording](../../examples/rakazo-google/2026-11-30-16-30-01) if OCR cannot run:

> Run only “Google | Send navigation keys (unverified)” using RPA Sandbox MCP with allow_unverified=true. Return the final screenshot only if I explicitly approve sharing the screen. Do not report the page as verified based on a zero exit code.

For an approved screenshot add `include_image: true`. Without a vision-capable model, have a person check the VNC screen. Existing OCR checkpoints are not silently bypassed. An OCR adapter and input-only unverified replay are separate paths.

[See the before-and-after VNC captures and verification scope.](../../examples/rakazo-google/README.md#what-was-verified)

## Troubleshooting

- **Google did not pass its OCR check:** Look at the dedicated VNC guest. A consent page, CAPTCHA, sign-in screen, or browser in full-screen kiosk mode can prevent the expected text and address bar from being visible. Stop and inspect rather than treating the replay as successful.
