# Connect RPA Sandbox to Rakazo

[한국어](rakazo-integration.ko.md) · [Google homepage example](../examples/rakazo-google/README.md)

## Use an agent with fewer computer-use (CUA) calls

In a direct computer-use loop, an agent may need screenshots and input decisions as it works through a GUI. Here the agent selects a saved workflow and reviews the result, while RPA Sandbox handles the individual inputs and screen checks. This changes which steps need the model; it does not establish an exact call count.

Use a self-hosted Rakazo bot to find, inspect, and run saved RPA Sandbox workflows. Rakazo chooses the workflow and reads the result. RPA Sandbox sends the recorded input to an approved VNC desktop and checks what is visible with OCR.

```text
Rakazo bot → local stdio MCP connection → RPA Sandbox on the host → dedicated VNC guest
```

Rakazo's own `/api/mcp` endpoint is for external clients that want to call Rakazo. To give a Rakazo bot RPA Sandbox tools, add an **outbound** MCP integration in Rakazo instead.

## 1. Install on a Linux Docker host

Use Docker Engine with Compose v2, Bash, curl, Python 3, and enough disk space for the OCR runtime. The installer puts files under `~/Containers/RPA-Sandbox`, verifies the GitHub release SHA-256 digest, builds an isolated Python 3.11 CPU OCR image, and starts the MCP service without publishing a port. The first build and model download may take several minutes.

The [Linux installer](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/tree/linux/sandbox-mcp/examples/rakazo-google/self-host) is maintained separately. From a checkout of `main`:

```sh
git clone --branch linux/sandbox-mcp --single-branch \
  https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent.git ../rpa-sandbox-linux
bash ../rpa-sandbox-linux/examples/rakazo-google/self-host/install-host.sh
root="$HOME/Containers/RPA-Sandbox"
cp -a examples/rakazo-google/2026-11-30-16-30-00 "$root/recordings/"
# v0.5.34+ only: cp -a examples/rakazo-google/2026-11-30-16-30-01 "$root/recordings/"
```

Attach only a **dedicated VNC test desktop** to the MCP network; open and focus Firefox or Chromium there with a disposable profile and no personal sign-in. The default target is `rpa-google-browser:5900` on the Compose network. Set `RPA_VNC_HOST` and `RPA_VNC_PORT` in the private `$root/local.env` if your target differs. Use `VNC_PASSWORD` there only if needed (mode `0600`); do not commit or paste it into a prompt. Run the installer again after changing those settings. Use a host firewall or an isolated VM to block unrelated private services from the guest. Do not publish an unauthenticated VNC port.

```sh
python3 "$root/setup/verify-host.py" "$root"
```

The host test checks MCP initialization and finds the recordings using `rpa_list_workflows`. Keep workspace files in `workspaces/` and recordings you trust to execute in `recordings/`. Only the sidecar, not Rakazo, mounts those folders. Imported recordings can contain code; review them before making them available to a bot.

## 2. Add the MCP server in Rakazo

Rakazo supports local stdio MCP on self-hosted deployments. In Docker, the stdio command must be available inside both the API and worker containers, even when the MCP server itself lives on the Linux host.


Copy [the Compose override fragment](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/blob/linux/sandbox-mcp/examples/rakazo-google/self-host/rakazo-mcp.override.example.yml) into your Rakazo Compose configuration without replacing existing mounts. In the Rakazo Compose environment, set:

```dotenv
RPA_HOME=/absolute/path/to/Containers/RPA-Sandbox
MCP_STDIO_ENABLED=true
MCP_STDIO_ALLOWED_COMMANDS=/rpa-bridge/rpa-mcp-relay
RAKAZO_ADMIN_EMAILS=your-verified-rakazo-account@example.org
```

Preserve other verified administrators. The API and worker need matching access to the Unix socket: the standard Rakazo Docker image runs them as UID 1000; this example uses an install user with UID 1000 as well. Check the UID rather than making the socket directory world-writable. Recreate only the API and worker with your normal Compose command (including the new fragment).

1. Have the server operator make only a dedicated RPA launcher available to both containers. The command should point to one predetermined service, accept no arbitrary command, and pass no caller-supplied environment on to the service. No Docker socket, host home directory, general-purpose shell, Python interpreter, or SSH command should be added to the MCP allowlist for this integration.
2. Enable local MCP with `MCP_STDIO_ENABLED=true` and set `MCP_STDIO_ALLOWED_COMMANDS` to the dedicated launcher command, on both API and worker. An existing verified Rakazo administrator must add the server. See [Rakazo's self-hosted MCP settings](https://rakazo.com/docs/self-host-integrations/#mcp-servers).
3. In the Rakazo sidebar, open **Connect apps → Integrations → + → Manage MCP servers → Add server**, then select **STDIO**. Name it **RPA Sandbox**, set Command to `/rpa-bridge/rpa-mcp-relay`, and leave Arguments and Environment empty.
4. Choose **Verify and add** or **Test connection**. Confirm that the tools include `rpa_list_workflows`, `rpa_inspect_workflow`, and `rpa_replay_workflow`. Select the intended Space and choose **Use in this bot** for the demo bot. Approve first use if Rakazo asks.

A working stdio integration does not need an internet-facing MCP port or a server-wide exception for MCP access to private URLs. The RPA Sandbox process needs access only to its own files and the approved VNC target.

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

For an approved screenshot add `include_image: true`. Without a vision-capable model, have a person check the VNC screen. Existing OCR checkpoints are not silently bypassed. On an older x86 host whose PaddlePaddle wheel fails with an illegal instruction, the tested v0.5.33 deployment can instead use the optional English/Korean Tesseract adapter: `RPA_OCR_BACKEND=tesseract bash ../rpa-sandbox-linux/examples/rakazo-google/self-host/install-host.sh` (the adapter is pinned to v0.5.33). For the input-only replay, install the new bundle with `RPA_RELEASE_VERSION=v0.5.34` and no Tesseract flag. The no-OCR option is not an OCR engine.

[See the before-and-after VNC captures and verification scope.](../examples/rakazo-google/README.md#what-was-verified)

## Troubleshooting

- **Only HTTP and SSE appear:** Make sure the signed-in account has verified its email and is listed in `RAKAZO_ADMIN_EMAILS`. Also check that the API and worker were recreated after enabling stdio. Self-hosts without outbound mail must configure a supported [Rakazo email provider](https://rakazo.com/docs/self-host-integrations/) before the user can complete verification. Do not mark the account verified by editing the database.
- **The launcher cannot reach RPA Sandbox:** Run `verify-host.py` on the host. Check that the Unix socket exists, both mounts are present and read-only, and the UID can reach the socket. A network listener is not needed.
- **Google did not pass its OCR check:** Look at the dedicated VNC guest. A consent page, CAPTCHA, sign-in screen, or browser in full-screen kiosk mode can prevent the expected text and address bar from being visible. Stop and inspect rather than treating the replay as successful.
