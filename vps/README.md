# Self-hosted Agent Sandbox

[한국어](README.ko.md) · [Home-server verification and capture](TAILNET-TEST.md) · [Desktop GUI connection guide](DESKTOP-CONNECT.md)

## Quick Start

On a Linux VPS, save and review the script before running it as your normal user:

The URL below pins the VPS installer to its matching checksum set. For the VSIX and MCPB, see the [client installation guide](../docs/quickstart.en.md).

```sh
curl -fsSLo rpa-sandbox-install.sh \
  https://raw.githubusercontent.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/v0.5.45/vps/quick-install.sh
bash rpa-sandbox-install.sh --help
bash rpa-sandbox-install.sh
export PATH="$HOME/.local/bin:$PATH"
rpa-sandbox status
```

The installer shows the ASCII logo and progress, verifies the MCPB checksum, and creates `~/rpa-sandbox/{bin,config,isolated,skills,releases}`. It registers, enables and starts a loopback-only `systemd --user` service by default. It does not change Tailscale. A fresh install provisions only the private `/mcp/agent-sandboxes` profile and its gateway bearer, not a sandbox, default workspace or fixed VNC target. Agents can allocate their own sandboxes using the existing MCP tools, and the server owner can also preallocate locally. Re-running setup preserves existing configuration and credentials.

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
rpa-sandbox doctor https://vps.example-tailnet.ts.net:8443/mcp/agent-sandboxes \
  ~/rpa-sandbox/config/first-agent.token
```

Enter the HTTPS URL as a custom **Streamable HTTP** MCP endpoint in Rakazo or OpenBot and add the bearer token using its private credential field. Verify DNS, trusted TLS and discovery from each app server, not just from your desktop. Check Rakazo's deployment-owner/private endpoint rules before considering a deployment-wide private endpoint setting. [Rakazo MCP guide](https://rakazo.com/docs/self-host-integrations/#mcp-servers) · [OpenBot remote MCP example](https://openbot.run/plugins/omnisend)

To stop just this example route: `sudo tailscale serve --https=8443 off`.

## Keep managed sandboxes private

Use private Serve for the managed `agent-sandboxes` endpoint. Do not use public Funnel, forward an engine socket, or publish VNC/noVNC. The legacy tailnet verification report uses historical names and is not a new installation recipe.

## Optional: explicitly configured personal VNC

```sh
rpa-sandbox manage add-environment office-demo
rpa-sandbox manage add-token rakazo-office office-demo
rpa-sandbox manage add-token openbot-office office-demo
systemctl --user restart rpa-sandbox
```

This opt-in legacy profile does not create a sandbox. It is discovery-only unless the operator configures a dedicated external VNC host **and** port in a private `env_file` (see [the example](environment.example.json)) and enables `"allow_replay": true` in `config/gateway.json`. There is no implicit VNC target. Keep one canonical endpoint for each desktop and only replay reviewed recordings. Shell and managed sandbox lifecycle tools are not exposed on this fixed profile.

The installed [AGENTS.md](AGENTS.md) and [skill](skills/rpa-sandbox-vps/SKILL.md) teach agents to pause input and open the operator-approved, authenticated HTTPS noVNC viewer in their sandbox browser for human takeover. Wait for the user to return control before resuming. Import those instructions into the agent app if it does not read these files automatically. To create a workflow, record the user's demonstration with the existing RPA Sandbox recorder, review it in the approved workspace, then use the existing replay flow. This installer does not add MCP tools or provide a noVNC service.

## One MCP endpoint, one sandbox per agent

The fresh install already creates the **isolated** `/mcp/agent-sandboxes` profile. A previous install keeps its explicitly configured profiles and data, including any legacy `/mcp/default`; upgrading the software does not allocate or delete a sandbox. Use a VPS package and published core MCPB that both include isolated mode. The installer accepts `--bundle-tag vX.Y.Z` to select that published core tag and switch your existing install without replacing credentials or environments. The old v0.5.34 MCPB does not support this mode.

On a previous install that does not yet have this profile, add it once on a trusted private host (skip the first command on a fresh install). Make sure the service user has access to your Docker/Podman engine and Compose:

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
2. If no pair exists in protected agent storage, call the existing `rpa_sandbox_start` with `{"action":"allocate","agent_name":"Sage","sandbox_name":"Office demo"}`. It returns a UUID and a private token without starting a desktop. The optional `sandbox_name` and the agent name are nonunique labels, not authentication. Save both values in the agent host's protected credential store. If no protected store is available or the host records raw tool arguments/results, do not use this profile there. Never put the token in chat, a URL, or a shared file. In a shared Vault, save the token as `RPA_SANDBOX_TOKEN_<AGENT_KEY>` and its UUID as `RPA_SANDBOX_ID_<AGENT_KEY>` (for example, `RPA_SANDBOX_TOKEN_SAGE` and `RPA_SANDBOX_ID_SAGE`). Use the same stable, host- or operator-assigned key, unique within that Vault; do not derive it from a display name. Read and write only your own pair. Never use unscoped keys or overwrite an existing entry. If the pair is incomplete or invalid, or the key or ownership is unclear, ask the operator before writing or allocating.
3. Pass both values to each sandbox call, including after reconnecting. `rpa_sandbox_status` can check the allocation; `rpa_sandbox_start` starts its managed CPU desktop. Another sandbox's ID alone or paired with the wrong token is rejected. A valid UUID/token pair is a credential: anyone granted the profile who obtains the pair can use it, so never share it between agents.
4. An ordinary stop preserves data. With authorization, use `rpa_sandbox_remove` with both credentials and `{"confirm":true}` to permanently delete the sandbox and invalidate its pair. Do not allocate a replacement merely because an HTTP session expired.

Use `rpa_sandbox_start` to allocate or start, `rpa_sandbox_status` to inspect, `rpa_sandbox_stop` only to stop, and `rpa_sandbox_remove` only to permanently delete. Add `--allow-replay` at profile creation only where playback and screen reads are wanted; authoring and arbitrary shell tools are not exposed over this VPS gateway. HTTP request limits still apply, so if a first desktop build times out, check its status before repeating any action. These are per-sandbox application credentials on a shared host, not isolation from the host operator or container-engine administrator.

### Manage sandboxes as the server account

Use the Linux account that owns the gateway configuration and private profile data. Local admin commands do not need the gateway's HTTP bearer. Existing tokens cannot be recovered over MCP.

```sh
rpa-sandbox sandbox list
rpa-sandbox sandbox create Sage --sandbox-name 'Office demo'
# Substitute the UUID from list or create:
rpa-sandbox sandbox show YOUR_SANDBOX_UUID
```

The commands print JSON. Lists and details include the sandbox and agent names, creation time and last-used time (UTC, or null if never used). `create` allocates a UUID and reserves capacity, but does not start a desktop and does not print a token. Only `sandbox show YOUR_SANDBOX_UUID --include-token` reveals a token, so run it in a private terminal only when necessary and put it directly into protected agent credentials. Do not paste it into chat, CI logs or tickets. If there is more than one isolated profile, select one explicitly before the subcommand, for example `rpa-sandbox sandbox --profile agent-sandboxes list`.

Run `rpa-sandbox sandbox dispose YOUR_SANDBOX_UUID --confirm` only when permanent deletion is intended. It removes the sandbox data and invalidates its credentials. To pause instead, use the existing MCP `rpa_sandbox_stop` tool.

### Agent sandbox GPU

CPU is the default. Operators can set `isolated_graphics` to `mesa` or `nvidia` in an isolated environment. Agents can request the enabled mode using `rpa_sandbox_start` with their existing UUID/token. Stop the current container before switching modes. Container home volumes are separate per mode; the workspace UUID and token stay the same. Status `allowed_modes` lists requestable modes, not proof of device acceleration.

On native Linux, Docker selects NVIDIA GPUs via CDI UUID, and Podman uses CDI as well. The engine must be able to resolve the NVIDIA CDI device on its host. Windows and WSL keep Docker's existing GPU device-request path.

## Optional MCP file exchange

In a private managed-sandbox profile under `environments`, set `"allow_files": true`
and restart the gateway using your normal deployment procedure. Existing profiles
do not gain the tool automatically. Fixed VNC/replay-only profiles do not expose it.
Use the same authenticated endpoint with local loopback HTTP or your existing private
HTTPS proxy; do not expose plain HTTP to a LAN or the internet. In the desktop app,
`RPA_MCP_ALLOW_FILES=1` is an operator opt-in for the isolated Linux/macOS HTTP profile.
The VS Code local stdio provider uses its trusted workspace grant instead.

Once `rpa_sandbox_files` appears in the client's tools, send a small test file and
download it back. The private profile requires both the HTTP Bearer and the selected
sandbox UUID/token. Transfers are restricted to `Home → RPA Exchange`, do not
overwrite, and do not execute the file. MCP transfers up to 64 KiB per file; the
noVNC Files panel is the alternative for large files. Native Windows fixed-target
HTTP does not provide this managed-volume feature.

### Optional guest Java run

Separate operator permission: set `"allow_guest_dev": true` in the private
profile (or `RPA_MCP_ALLOW_GUEST_DEV=1` for the isolated desktop gateway).
For private standalone stdio use `RPA_ISOLATED_GUEST_DEV=1`. This exposes
only `rpa_sandbox_dev_run` with `action=run_java_source` and the sandbox ID/token,
not a shell or user-supplied host command. It reads `Hello.java` from that sandbox's
RPA Exchange; provision a JDK inside the guest separately. Running source gives
it the guest user's existing filesystem and network permissions. Enable it only
for approved code and dedicated private sandboxes. Take Over blocks new launches,
but does not terminate already-started guest processes.
