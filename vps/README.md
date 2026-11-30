# Self-hosted Agent Sandbox

[한국어](README.ko.md)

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

## Share the gateway, not credentials

```sh
rpa-sandbox manage add-environment office-demo
rpa-sandbox manage add-token rakazo-office office-demo
rpa-sandbox manage add-token openbot-office office-demo
systemctl --user restart rpa-sandbox
```

Profiles are discovery-only by default. Set `"allow_replay": true` in `config/gateway.json` only for a dedicated VNC target and reviewed executable recordings. Use a private `env_file` as shown in [the example](environment.example.json); keep a single canonical endpoint for each desktop. Arbitrary shell and VM lifecycle tools are not exposed.

The installed [AGENTS.md](AGENTS.md) and [skill](skills/rpa-sandbox-vps/SKILL.md) teach agents to pause input and open the operator-approved, authenticated HTTPS noVNC viewer in their sandbox browser for human takeover. Wait for the user to return control before resuming. Import those instructions into the agent app if it does not read these files automatically. To create a workflow, record the user's demonstration with the existing RPA Sandbox recorder, review it in the approved workspace, then use the existing replay flow. This installer does not add MCP tools or provide a noVNC service.
