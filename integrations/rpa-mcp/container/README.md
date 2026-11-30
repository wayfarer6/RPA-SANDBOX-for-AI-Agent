# RPA Sandbox MCP container (Linux)

[한국어](README.ko.md) · [Rakazo STDIO setup](../../../examples/rakazo-stdio/README.md)

This image bundles the RPA MCP server and Docker CLI. It does not run its own Docker daemon or expose an HTTP endpoint. The default starts a private, mode-0600 Unix socket for a trusted, same-host STDIO relay. It has no network access, published ports or Docker socket. There is no shared/default sandbox. Each agent uses its own UUID and token on every protected call. It can allocate through the existing start tool, or receive a sandbox from the local owner. This configuration can manage private workspace metadata but cannot start or connect to a desktop. It is not a read-only deployment.

## Start the packaged server

Use Docker with Compose v2+ on Linux. The package workflow builds and verifies **linux/amd64**. Run these commands from the repository root. For the [Rakazo Compose override](../../../examples/rakazo-stdio/rakazo.stdio.override.yml), copy the checked-in relay scripts to the installation directory too.

```sh
export RPA_STDIO_ROOT="$HOME/rpa-sandbox"
export RPA_STDIO_UID="$(id -u)" RPA_STDIO_GID="$(id -g)"
install -d -m 0700 "$RPA_STDIO_ROOT" "$RPA_STDIO_ROOT/ipc" "$RPA_STDIO_ROOT/workspaces/isolated"
cp -a examples/rakazo-stdio/setup "$RPA_STDIO_ROOT/"
docker compose -p rpa-mcp -f integrations/rpa-mcp/container/compose.yml pull
docker compose -p rpa-mcp -f integrations/rpa-mcp/container/compose.yml up -d
docker compose -p rpa-mcp -f integrations/rpa-mcp/container/compose.yml ps
```

The default image is `ghcr.io/wayfarer6/rpa-sandbox-mcp:main`. Set `RPA_MCP_IMAGE` to its published `sha-<commit>` tag or digest to pin the version. If running Rakazo, both its API and worker should use the same numeric UID as the MCP process. Mount only the MCP `ipc/` and relay `setup/` into those services; the [Rakazo walkthrough](../../../examples/rakazo-stdio/README.md) explains the exact entry, allowlist and checks. Don't add the Docker socket to Rakazo or OpenBot. This image's Unix socket is not a URL for clients that only support Streamable HTTP.

## Give each agent its own sandbox

An agent can allocate through `rpa_sandbox_start({"action":"allocate","agent_name":"Sage"})` without starting a desktop. Store the returned pair in its protected store. Alternatively the local owner may run this command, which does not print the token:

```sh
docker compose -p rpa-mcp -f integrations/rpa-mcp/container/compose.yml exec -T mcp \
  python3 /bundle/server/isolated.py --root "$RPA_STDIO_ROOT/workspaces/isolated" create -- "Sage"
```

Only when needed, replace the final arguments with `show UUID --include-token` in a private terminal. Put the UUID and token in the assigned agent's protected credential store. A different sandbox's token is denied. The assigned agent can permanently dispose of its workspace using the existing `rpa_sandbox_stop` with the pair, `action: "dispose"` and `confirm: true`. The local owner can also run `dispose UUID --confirm`. No new MCP tool names are needed. Isolated data persist under `$RPA_STDIO_ROOT/workspaces/isolated`. The default limit is 8 sandboxes, configurable with `RPA_ISOLATED_LIMIT`. This deployment does not mount, migrate, or remove old shared workspaces or recordings.

See the [setup, reconnect and disposal guide](../../../docs/isolated-sandboxes.en.md).

## Optional: start a desktop with host Docker

**Mounting a rootful Docker daemon's socket gives the MCP container effectively root access to the host.** Read-only rootfs and capability drops do not restrict what a client can ask the daemon to do. Use a dedicated Linux machine/VM and trusted callers only. Do not mount the socket into a public desktop connector or expose this configuration to untrusted agents. The opt-in also uses the Linux host network so MCP can reach the generated desktop's VNC listener on host loopback. It still publishes no MCP port. Use the base configuration if you only need to manage isolated workspace metadata.

On Linux with rootful Docker, first ensure the Unix socket's group is restricted, then apply the override:

```sh
export RPA_DOCKER_SOCKET=/var/run/docker.sock
test -S "$RPA_DOCKER_SOCKET"
export RPA_DOCKER_GID="$(stat -c '%g' "$RPA_DOCKER_SOCKET")"
dc() {
  docker compose -p rpa-mcp \
    -f integrations/rpa-mcp/container/compose.yml \
    -f integrations/rpa-mcp/container/compose.docker-socket.yml "$@"
}
dc config --quiet && dc up -d
dc exec -T mcp docker info --format '{{.ServerVersion}}'
dc exec -T mcp docker compose version
```

The host and container must use the same absolute, dedicated workspace path; a sibling desktop created by the host daemon uses this path for its own data mount. From the connected trusted client, call `rpa_sandbox_start` with the sandbox UUID and token, then use the same pair to call `rpa_sandbox_status`. The first call may take longer while Docker downloads the desktop dependencies. OCR checks are not tested by the plain MCP smoke test; models may require an initial download.

To undo the elevated configuration, first call `rpa_sandbox_stop` for the desktop, then run the base `docker compose ... up -d` **without** the socket override. For complete sidecar shutdown, run base Compose with `down`. Neither procedure deletes recordings or workspaces.


## Build and verify from source

```sh
bash integrations/rpa-mcp/container/smoke.sh
```

The smoke test builds the image and checks that it has no network, published ports, daemon socket, or shared workspace. It calls MCP initialize, tool discovery, and skill reading through the Unix socket, then verifies owner and agent allocation/disposal, unchanged MCP tool names, cross-sandbox credential denial, and server restart. It does not start a desktop or run a workflow. Maintainers can manually run **RPA MCP container** on `main` with **publish** enabled; the workflow builds and tests the image before pushing it to GitHub Packages. First-time maintainers should verify the package visibility in GitHub Packages before documenting anonymous pulls.
