#!/usr/bin/env bash
set -euo pipefail
umask 077
if [[ $# -eq 1 && ( "$1" == --help || "$1" == -h ) ]]; then
  cat <<'EOF'
Self-hosted Agent Sandbox · RPA Sandbox for VPS
Usage: bash quick-install.sh [--home DIR] [--python PYTHON] [--ocr none|paddle]
                             [--port PORT] [--bundle-tag vX.Y.Z] [--no-start] [--install-deps] [--dry-run]
Downloads the installer and companion files, verifies checksums, and installs
as your regular user. Do not run this command with sudo.
EOF
  exit 0
fi
if (( EUID == 0 )); then echo 'Run as your regular user, without sudo.' >&2; exit 1; fi
for command in curl sha256sum mktemp; do command -v "$command" >/dev/null || { echo "Missing $command" >&2; exit 1; }; done
base=https://raw.githubusercontent.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/desktop-v0.1.16/vps
files=(install.sh gateway.py cli.py manage.py smoke.py AGENTS.md skills/rpa-sandbox-vps/SKILL.md)
tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT
printf 'RPA Sandbox for VPS: downloading installer files…\n'
mkdir -p -- "$tmp/skills/rpa-sandbox-vps"
for f in SHA256SUMS "${files[@]}"; do
  curl --proto '=https' -fsSL --retry 2 --max-time 30 "$base/$f" -o "$tmp/$f"
done
(cd "$tmp" && sha256sum --check --strict SHA256SUMS)
bash "$tmp/install.sh" "$@"
