# Self-hosted Agent Sandbox

[한국어](README.ko.md) · [Home-server verification and capture](TAILNET-TEST.md) · [Desktop GUI connection guide](DESKTOP-CONNECT.md)

## Quick Start

On a Linux VPS, save and review the script before running it as your normal user:

```sh
curl -fsSLo rpa-sandbox-install.sh \
  https://raw.githubusercontent.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/desktop-v0.1.12/vps/quick-install.sh
bash rpa-sandbox-install.sh --help
bash rpa-sandbox-install.sh
export PATH="$HOME/.local/bin:$PATH"
rpa-sandbox status
```

The installer shows the ASCII logo and progress, verifies the MCPB checksum, and creates `~/rpa-sandbox/{bin,config,workspaces,recordings,skills,releases}`. It registers, enables and starts a loopback-only `systemd --user` service by default. It does not change Tailscale. Re-running setup preserves existing configuration and credentials.

Prerequisites: Python 3.11+, Bash, curl, sha256sum, and working rootless Podman or non-sudo Docker. Setup stops before writing the installation when neither engine works without sudo. On trusted Docker hosts only, `sudo usermod -aG docker "$USER"` grants root-equivalent control; sign out and back in afterward. On Debian/Ubuntu, use `--install-deps` to explicitly allow basic package installation via sudo. Use `--no-start` to defer service registration and startup, `--dry-run` to preview local setup, and `--ocr paddle` on supported hardware/Python to install CPU OCR and Robot Framework at first install.

```sh
rpa-sandbox help
rpa-sandbox doctor
# If installed with --no-start:
rpa-sandbox service install
systemctl --user enable --now rpa-sandbox
journalctl --user -u rpa-sandbox -n 50 --no-pager
```

Startup before login after a reboot may require `sudo loginctl enable-linger "$USER"`. Do not also run foreground `rpa-sandbox start` when systemd owns the port.

## Private HTTPS with Tailscale

Connect the VPS and actual MCP client runtime to the same tailnet. Enable MagicDNS and HTTPS if needed. Check existing routes and choose an unused port; 8443 is just an example. Do not open a firewall port or enable Funnel. [Tailscale Serve reference](https://tailscale.com/docs/reference/tailscale-cli/serve)

```sh
tailscale serve status
sudo tailscale serve --bg --https=8443 http://127.0.0.1:8787
tailscale serve status
# Substitute the real HTTPS origin shown by Serve:
rpa-sandbox manage allow-origin https://vps.example-tailnet.ts.net:8443
systemctl --user restart rpa-sandbox
rpa-sandbox doctor https://vps.example-tailnet.ts.net:8443/mcp/default \
  ~/rpa-sandbox/config/default-agent.token
```

Enter the HTTPS URL as a custom **Streamable HTTP** MCP endpoint in Rakazo or OpenBot and add the bearer token using its private credential field. Verify DNS, trusted TLS and discovery from each app server, not just from your desktop. Check Rakazo's deployment-owner/private endpoint rules before considering a deployment-wide private endpoint setting. [Rakazo MCP guide](https://rakazo.com/docs/self-host-integrations/#mcp-servers) · [OpenBot remote MCP example](https://openbot.run/plugins/omnisend)

To stop just this example route: `sudo tailscale serve --https=8443 off`.

## Optional: public HTTPS for clients that cannot join the tailnet

If a remote device can join your tailnet, keep using **Serve**. For a client that cannot, [Tailscale Funnel](https://tailscale.com/docs/features/tailscale-funnel) can publish an HTTPS URL **to the public internet**. Use a separate, discovery-only gateway with clean folders and dedicated bearer tokens. Do not publish private recordings, playback access, VNC, or noVNC. Keep authentication enabled.

```sh
# Use the installer downloaded in Quick Start:
RPA_SKIP_PATH_LINK=1 RPA_SERVICE_NAME=rpa-sandbox-public \
  bash rpa-sandbox-install.sh --home "$HOME/rpa-sandbox-public" --port 8788
tailscale funnel status
# Only if 10000 is unused; do not reuse your existing Serve port.
sudo tailscale funnel --bg --https=10000 http://127.0.0.1:8788
# Substitute the exact HTTPS origin printed by Funnel:
"$HOME/rpa-sandbox-public/bin/rpa-sandbox" manage allow-origin https://vps.example-tailnet.ts.net:10000
systemctl --user restart rpa-sandbox-public
```

Register `https://…:10000/mcp/default` with this instance's dedicated token. An unauthenticated request must fail. Funnel requires MagicDNS, HTTPS certificates, and permission in tailnet policy. Turn off just this route with `sudo tailscale funnel --https=10000 off`. This option was not enabled for the documented private test.

## Share the gateway, not credentials

```sh
rpa-sandbox manage add-environment office-demo
rpa-sandbox manage add-token rakazo-office office-demo
rpa-sandbox manage add-token openbot-office office-demo
systemctl --user restart rpa-sandbox
```

Profiles are discovery-only by default. Set `"allow_replay": true` in `config/gateway.json` only for a dedicated VNC target and reviewed executable recordings. Use a private `env_file` as shown in [the example](environment.example.json); keep a single canonical endpoint for each desktop. Arbitrary shell and VM lifecycle tools are not exposed.

The installed [AGENTS.md](AGENTS.md) and [skill](skills/rpa-sandbox-vps/SKILL.md) teach agents to pause input and open the operator-approved, authenticated HTTPS noVNC viewer in their sandbox browser for human takeover. Wait for the user to return control before resuming. Import those instructions into the agent app if it does not read these files automatically. To create a workflow, record the user's demonstration with the existing RPA Sandbox recorder, review it in the approved workspace, then use the existing replay flow. This installer does not add MCP tools or provide a noVNC service.

## Optional: one MCP endpoint, a sandbox per agent

This uses a separate **isolated** profile. The existing `/mcp/default` profile and its data do not change. Use a VPS package and published core MCPB that both include isolated mode. The installer accepts `--bundle-tag vX.Y.Z` to select that published core tag and switch your existing install without replacing credentials or environments. The old v0.5.34 MCPB does not support this mode.

On a private, trusted host, with Docker and its Compose plugin available to the service user:

```sh
rpa-sandbox manage add-isolated-environment agent-sandboxes --engine docker --limit 8
rpa-sandbox manage add-token sage agent-sandboxes
rpa-sandbox manage add-token atlas agent-sandboxes
systemctl --user restart rpa-sandbox
rpa-sandbox doctor http://127.0.0.1:8787/mcp/agent-sandboxes \
  ~/rpa-sandbox/config/sage.token
```

Rootless Podman with Compose is an alternative: choose `--engine podman`. On a different machine, use the same endpoint path at your **private** HTTPS Serve URL and configure the exact origin as above. Do not use public Funnel for an isolated profile or expose the engine socket. Gateway authentication and sandbox credentials are separate:

1. Configure the per-agent gateway bearer in its MCP connection's private settings.
2. Call `rpa_sandbox_create` once with your agent display name in `agent_name` (a label only, not authentication). Save the returned `sandbox_id` and `sandbox_token` together in the agent host's protected credential store. If no protected store is available or the host records raw tool arguments/results, do not use this profile there. Never put the token in chat, a URL, or a shared file.
3. Pass both values to each sandbox call, including after reconnecting. `rpa_sandbox_status` can check the allocation; `rpa_sandbox_start` starts its managed CPU desktop. Another sandbox's ID alone or paired with the wrong token is rejected. A valid UUID/token pair is a credential: anyone granted the profile who obtains the pair can use it, so never share it between agents.
4. Stop preserves data. With authorization, `rpa_sandbox_dispose` with `confirm: true` permanently removes the sandbox and invalidates the pair. Do not create a replacement merely because an HTTP session expired.

This endpoint enables managed sandbox lifecycle and discovery. Add `--allow-replay` at profile creation only where playback and screen reads are wanted; authoring and arbitrary shell tools are not exposed over this VPS gateway. HTTP request limits still apply, so if a first desktop build times out, check its status before repeating any action. These are per-sandbox application credentials on a shared host, not isolation from the host operator or container-engine administrator.
