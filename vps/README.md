# Self-hosted Agent Sandbox

[한국어](README.ko.md) · [Home-server verification and capture](TAILNET-TEST.md) · [Desktop GUI connection guide](DESKTOP-CONNECT.md)

## Quick Start

On a Linux VPS, save and review the script before running it as your normal user:

```sh
curl -fsSLo rpa-sandbox-install.sh \
  https://raw.githubusercontent.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/rpa-sandbox-for-vps/vps/quick-install.sh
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
