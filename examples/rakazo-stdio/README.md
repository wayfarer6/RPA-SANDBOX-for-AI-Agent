# Connect a self-hosted Rakazo server to RPA Sandbox over STDIO

[한국어](README.ko.md) · [Rakazo integration overview](../../docs/integrations/rakazo-integration.en.md)

**For administrators running Rakazo with Docker Compose.** The Rakazo desktop app can run anywhere, but the STDIO command runs inside the **Rakazo API and worker containers**. This example runs RPA Sandbox on the same Linux host. It does not require a Mac, Tailscale, a public URL, or a bearer token. These settings do not apply to Rakazo Cloud.

```text
Rakazo API/worker → dedicated allowlisted STDIO command → Unix socket → RPA Sandbox
```

If you already use the published [RPA MCP container](../../integrations/rpa-mcp/container/README.md), start it with its own Compose file and skip the manual bundle and image steps below. Then continue at step 3.

## 1. Prepare a dedicated test directory

Copy this entire example directory to its own location on the Linux host. Do not overwrite your existing Rakazo installation or point it at personal recordings. You need Docker with Compose, curl, Python 3, sha256sum, and a verified Rakazo administrator account.

1. From your Rakazo project, run `docker compose exec -T api id` and `docker compose exec -T worker id`. Use your usual Compose files or wrapper if your deployment has more than one file.
2. The example assumes both containers use `1000:1000`. If yours does not, match the ownership of the **dedicated data and socket directories** and set `RPA_STDIO_UID` and `RPA_STDIO_GID`. Do not make the socket accessible to everyone.
3. From the example directory, download the pinned release and compare it with GitHub's published SHA-256 digest:

```sh
mkdir -p bundle ipc recordings workspaces/default
chmod 0755 setup/rpa-mcp-relay
repo=wayfarer6/RPA-SANDBOX-for-AI-Agent
tag=v0.5.46
curl -fsSL "https://api.github.com/repos/$repo/releases/tags/$tag" -o release.json
curl -fsSL "https://github.com/$repo/releases/download/$tag/rpa-sandbox.mcpb" -o rpa-sandbox.mcpb
sha=$(python3 -c 'import json; print(next(a["digest"] for a in json.load(open("release.json"))["assets"] if a["name"] == "rpa-sandbox.mcpb").removeprefix("sha256:"))')
test "${#sha}" -eq 64 && printf '%s  %s\n' "$sha" rpa-sandbox.mcpb | sha256sum -c - &&
  python3 -m zipfile -e rpa-sandbox.mcpb bundle
```

Stop unless you see `rpa-sandbox.mcpb: OK`.

## 2. Start the RPA container that provides the socket

```sh
curl -fsSL "https://raw.githubusercontent.com/$repo/$tag/requirements.txt" -o requirements.txt
docker build -t local/rpa-stdio-demo:bookworm .
docker compose -p rpa-stdio-demo -f compose.rpa-stdio.yml up -d
test -S ipc/rpa.sock && echo 'RPA socket ready'
```

This example disables networking and publishes no ports. Start with an empty test workspace and only list workflows. The bundle advertises replay tools too, but this example has no VNC target and does not filter the catalog into a read-only set.

## 3. Apply the same settings to the Rakazo API and worker

Set `RPA_STDIO_ROOT` to the example directory's absolute path. Add the [STDIO override](rakazo.stdio.override.yml) **after** your existing Rakazo Compose files. It does three things:

- Sets `MCP_STDIO_ENABLED=true` on both services.
- Adds `/rpa-bridge/rpa-mcp-relay` to `MCP_STDIO_ALLOWED_COMMANDS`. If you already use other allowed commands, keep them and add only this launcher to the existing list. Do not allowlist a general shell or interpreter.
- Mounts `setup` and `ipc` read-only inside both containers. Do not mount the Docker socket.

This sample command assumes Rakazo already uses `docker-compose.images.yml` and `docker-compose.override.yml`. Substitute your actual filenames but retain the existing files and `.env`. **The apply step recreates the API and worker briefly**; do it while no jobs are running.

```sh
export RPA_STDIO_ROOT=/absolute/path/to/rakazo-stdio
cd /absolute/path/to/rakazo-container
dc() {
  docker compose --env-file .env \
    -f docker-compose.images.yml -f docker-compose.override.yml \
    -f "$RPA_STDIO_ROOT/rakazo.stdio.override.yml" "$@"
}
dc config --quiet &&
  dc up -d --no-deps api worker
dc exec -T api node /rpa-bridge/check.js
dc exec -T worker node /rpa-bridge/check.js
```

Both should print `initialize: OK`, `tools/list: OK`, and `rpa_list_workflows: OK`. An empty workflow list is fine.

![Recorded home-server terminal output of the Rakazo STDIO verification](homeserver-stdio.png)

[Read the plain-text output](homeserver-stdio.txt). The image renders real terminal output from the home server. The public v0.5.34 MCPB digest matched; disposable API/worker test containers made from the same image as live Rakazo each discovered 29 tools and called `rpa_list_workflows`. The temporary setup was removed and the live API/worker were not replaced. **This did not test Rakazo account registration or a bot chat call.**

## 4. Register and verify from the Rakazo app

As a verified Rakazo admin, go to **Connect apps → Manage MCP servers → Add server → STDIO** and enter `/rpa-bridge/rpa-mcp-relay` as the command. Leave arguments and environment variables empty. Run **Test connection**, assign it only to your test bot, and ask in a new chat: “Call only the RPA Sandbox MCP tool `rpa_list_workflows`. Do not replay anything.” Verify the successful tool call in the chat trace. [Official Rakazo STDIO docs](https://rakazo.com/docs/self-host-integrations/#mcp-servers)

| Symptom | What to check |
| --- | --- |
| STDIO is missing | Check the verified admin email and server-side STDIO setting. |
| Command not allowed | Check the exact path and allowlist in both API and worker. |
| `ENOENT` or `EACCES` | Check the socket, both mount paths, owner UID/GID and executable bit. |
| Test connection works but chat does not | Run `check.js` in the worker, then check the MCP's Space and bot assignment. |

**Rollback:** Disable or remove the test MCP entry. Use your regular Compose command **without** this override to recreate only API and worker. Then, from the example directory, run `docker compose -p rpa-stdio-demo -f compose.rpa-stdio.yml down`. Leave unrelated services and volumes alone.
