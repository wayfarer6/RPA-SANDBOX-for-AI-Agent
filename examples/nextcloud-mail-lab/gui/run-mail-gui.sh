#!/bin/bash
set -euo pipefail
: "${RPA_QA_ROOT:?folder containing bundle, venv and source}"
: "${RPA_WORKSPACE:?isolated workflow state directory}"
: "${RPA_VNC_BOX:=rpa-synthetic-office-stable-0533}"
: "${RPA_PODMAN:=/opt/podman/bin/podman}"
work="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo="$(cd "$work/../../.." && pwd)"
: "${RPA_OFFICE_DRIVER_DIR:=$repo/examples/desktop-office}"
mkdir -p "$RPA_WORKSPACE"
cache="$(mktemp -d /tmp/rpa-mail.XXXXXX)"
trap 'rmdir "$cache" 2>/dev/null || true' EXIT
export TMPDIR="$cache"
test "$("$RPA_PODMAN" ps --format '{{.Names}}')" = "$RPA_VNC_BOX"
port="$("$RPA_PODMAN" port "$RPA_VNC_BOX" 5900/tcp | awk -F: '$1=="127.0.0.1"{print $NF; exit}')"
test -n "$port"
export VNC_PASSWORD="$("$RPA_PODMAN" exec "$RPA_VNC_BOX" sh -c 'cat /tmp/runtime-$(id -u)/vnc-password')"
"$RPA_QA_ROOT/venv/bin/python" "$work/nextcloud_mail_rpa.py" \
  --root http://host.containers.internal:18087 --isolated-ssh-lab \
  --work "$RPA_WORKSPACE" --port "$port" \
  --mcpb-dir "$RPA_QA_ROOT/bundle" \
  --office-driver-dir "$RPA_OFFICE_DRIVER_DIR" "$@"
