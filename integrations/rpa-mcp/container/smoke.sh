#!/usr/bin/env bash
set -Eeuo pipefail

here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
root="$(cd -- "$here/../../.." && pwd)"
export RPA_MCP_IMAGE="${1:-local/rpa-mcp:smoke}"
export RPA_STDIO_UID="$(id -u)" RPA_STDIO_GID="$(id -g)"
RPA_STDIO_ROOT="$(mktemp -d)"
export RPA_STDIO_ROOT
mkdir -p "$RPA_STDIO_ROOT/"{ipc,recordings,workspaces/default}
project="rpa-mcp-smoke-$$"
dc() { docker compose -p "$project" -f "$here/compose.yml" "$@"; }
cleanup() {
  dc down --timeout 3 || true
  rm -rf -- "$RPA_STDIO_ROOT"
}
trap cleanup EXIT
docker build -f "$here/Dockerfile" \
  --label "org.opencontainers.image.revision=$(git -C "$root" rev-parse HEAD)" \
  -t "$RPA_MCP_IMAGE" "$root"
dc config --quiet
dc up -d --pull never
cid="$(dc ps -q mcp)"
test "$(docker inspect --format '{{.HostConfig.NetworkMode}}' "$cid")" = none
test "$(docker inspect --format '{{.HostConfig.ReadonlyRootfs}}' "$cid")" = true
test "$(docker inspect --format '{{len .HostConfig.PortBindings}}' "$cid")" = 0
test "$(docker inspect --format '{{range .Mounts}}{{if eq .Destination "/var/run/docker.sock"}}found{{end}}{{end}}' "$cid")" = ''
dc exec -T mcp docker compose version
python3 "$here/smoke.py" "$RPA_STDIO_ROOT/ipc/rpa.sock"

isolated_dc=(docker compose -p "$project" -f "$here/compose.yml" -f "$here/compose.isolated.yml")
"${isolated_dc[@]}" config --quiet
"${isolated_dc[@]}" up -d --pull never
python3 "$here/smoke_isolated.py" "$RPA_STDIO_ROOT/ipc/rpa.sock" "${isolated_dc[@]}" restart mcp
