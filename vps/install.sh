#!/usr/bin/env bash
set -euo pipefail
umask 077

PRODUCT=rpa-sandbox-for-vps
VERSION=v0.5.37
SWITCH_BUNDLE=0
ROOT="${HOME:?}/rpa-sandbox"
PYTHON="${PYTHON:-python3}"
OCR=none
PORT=8787
DRY_RUN=0
START_SERVICE=1
INSTALL_DEPS=0
RPA_SKIP_PATH_LINK="${RPA_SKIP_PATH_LINK:-0}"
SERVICE_NAME="${RPA_SERVICE_NAME:-rpa-sandbox}"
SOURCE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"

usage() {
  cat <<'EOF'
rpa-sandbox-for-vps installer (Linux)

Usage: bash install.sh [--home DIR] [--python PYTHON] [--ocr none|paddle] [--port PORT] [--bundle-tag vX.Y.Z] [--no-start] [--install-deps] [--dry-run]

Defaults: ~/rpa-sandbox, python3, no OCR dependencies, 127.0.0.1:8787.
--dry-run    Show the steps without writing files, downloading, or running Tailscale.
--no-start   Skip systemd registration and startup.
--install-deps  Use sudo apt-get for basic prerequisites (Debian/Ubuntu).
--ocr paddle Install the release's CPU OCR and Robot Framework dependencies.
--bundle-tag Install a specific published, checksum-verified MCPB release.
             If already installed, switch the gateway to the selected bundle.
EOF
}
while (( $# )); do
  case "$1" in
    --home|--python|--ocr|--port|--bundle-tag)
      (( $# >= 2 )) && [[ -n "$2" && "$2" != --* ]] || { usage >&2; exit 2; }
      case "$1" in
        --home) ROOT=$2 ;; --python) PYTHON=$2 ;; --ocr) OCR=$2 ;; --port) PORT=$2 ;;
        --bundle-tag) VERSION=$2; SWITCH_BUNDLE=1 ;;
      esac
      shift 2 ;;
    --dry-run) DRY_RUN=1; shift ;;
    --no-start) START_SERVICE=0; shift ;;
    --install-deps) INSTALL_DEPS=1; shift ;;
    --help|-h) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage >&2; exit 2 ;;
  esac
done
step() { printf '\n[%s] %s\n' "$1" "$2"; }
fail() { printf '\nError: %s\n' "$*" >&2; exit 1; }
if [[ -t 1 && -z "${NO_COLOR:-}" ]]; then printf '\033[1;36m'; fi
cat <<'EOF'
       .--------------------.
       |                    |
       |        |\          |   Welcome to RPA Sandbox for VPS
       |        | >         |   Self-hosted Agent Sandbox
       |        |/          |
       |                    |
       '--------------------'
                |  |
             ---'  '---
EOF
if [[ -t 1 && -z "${NO_COLOR:-}" ]]; then printf '\033[0m'; fi
printf 'Install: %s\nBundle: %s | OCR: %s | Local port: %s\n' "$ROOT" "$VERSION" "$OCR" "$PORT"
[[ "$ROOT" == /* && "$ROOT" != / && "$ROOT" != *$'\n'* ]] || fail 'Use an absolute home directory other than /.'
[[ "$VERSION" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]] || fail 'Require a published core tag formatted as vX.Y.Z.'
[[ "$OCR" == none || "$OCR" == paddle ]] || fail 'OCR must be none or paddle.'
[[ "$PORT" =~ ^[1-9][0-9]{0,4}$ ]] && ((PORT >= 1024 && PORT <= 65535)) || fail 'Choose a non-root local port, 1024–65535.'

[[ "$SERVICE_NAME" =~ ^rpa-sandbox(-[a-z0-9-]{1,32})?$ ]] || fail "Invalid service name."

step 1/5 'Check Linux, container engine access, and prerequisites'
if (( DRY_RUN )); then
  step 2/5 'Download the pinned MCPB and verify its SHA-256'
  step 3/5 'Install the gateway and prepare its Python runtime'
  step 4/5 'Create a private MCP profile and credential; no sandbox is created'
  step 5/5 'Start the user service by default and print private HTTPS commands'
  printf '\nDry run complete. No files or network settings changed.\n'
  exit 0
fi
[[ $(uname -s) == Linux ]] || fail 'Run the installer on a Linux VPS.'
(( EUID != 0 )) || fail 'Run as your regular user, without sudo.'
ENGINE=
if command -v podman >/dev/null && timeout 12 podman info >/dev/null 2>&1; then ENGINE=Podman; fi
if [[ -z "$ENGINE" ]] && command -v docker >/dev/null && timeout 12 docker info >/dev/null 2>&1; then ENGINE=Docker; fi
if [[ -z "$ENGINE" ]]; then
  cat >&2 <<'EOF'

No container engine is usable as this user. No RPA files were installed.
Prefer a working rootless Podman setup, or on a trusted Docker host:
  sudo usermod -aG docker "$USER"
Sign out and back in, then verify: docker info
The docker group grants root-equivalent access on the host.
If the Docker daemon is not running, group membership alone will not fix it.
EOF
  exit 1
fi
printf 'Container engine: %s (works without sudo)\n' "$ENGINE"
if (( START_SERVICE )); then
  command -v systemctl >/dev/null && systemctl --user show-environment >/dev/null 2>&1 ||
    fail 'The systemd user manager is unavailable. Use a systemd login session or add --no-start.'
fi
if (( INSTALL_DEPS )); then
  command -v sudo >/dev/null && command -v apt-get >/dev/null ||
    fail '--install-deps needs sudo and apt-get (Debian/Ubuntu). Install prerequisites manually here.'
  sudo apt-get update
  deps=(python3 curl ca-certificates coreutils)
  if [[ "$OCR" == paddle ]]; then deps+=(python3-venv libgomp1 libgl1); fi
  sudo apt-get install -y "${deps[@]}"
fi
for cmd in "$PYTHON" curl sha256sum; do command -v "$cmd" >/dev/null || fail "Missing $cmd"; done
PYTHON="$(command -v "$PYTHON")"
PYTHON="$(cd -- "$(dirname -- "$PYTHON")" && pwd -P)/$(basename -- "$PYTHON")"
"$PYTHON" -c 'import sys; assert sys.version_info >= (3, 11), "Python >= 3.11 is required"'
if [[ "$OCR" == paddle && $(uname -m) == x86_64 ]] && ! grep -qw avx /proc/cpuinfo; then
  fail 'CPU AVX is unavailable. Use --ocr none or a supported OCR runtime.'
fi
[[ -f "$SOURCE/gateway.py" && -f "$SOURCE/manage.py" && -f "$SOURCE/smoke.py" && -f "$SOURCE/cli.py" && -f "$SOURCE/AGENTS.md" && -f "$SOURCE/skills/rpa-sandbox-vps/SKILL.md" ]] || fail 'Unpack the entire archive, including gateway.py.'
mkdir -p -- "$ROOT"
ROOT="$(cd -- "$ROOT" && pwd -P)"
mkdir -p -- "$ROOT"/{bin,config,releases,skills/rpa-sandbox-vps}
# Refuse to leak secrets through a pre-existing permissive configuration directory.
chmod 700 "$ROOT/config"
tmp="$(mktemp -d "$ROOT/releases/.install.XXXXXX")"
trap 'rm -rf -- "$tmp"' EXIT

step 2/5 'Download the pinned MCPB and verify its SHA-256'
if [[ ! -f "$ROOT/releases/$VERSION/server/server.py" ]]; then
  api="https://api.github.com/repos/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/tags/$VERSION"
  info="$(curl --proto '=https' --fail --silent --show-error --location --retry 2 "$api" |
    "$PYTHON" -c 'import json,sys; a=next(a for a in json.load(sys.stdin)["assets"] if a["name"]=="rpa-sandbox.mcpb"); print(a["browser_download_url"],(a.get("digest") or "").removeprefix("sha256:"))')"
  read -r url sha <<< "$info"
  [[ "$url" == "https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/download/$VERSION/rpa-sandbox.mcpb" && "$sha" =~ ^[0-9a-f]{64}$ ]] || fail 'Release URL or checksum was unexpected.'
  curl --proto '=https' --fail --silent --show-error --location --retry 2 "$url" -o "$tmp/bundle.mcpb"
  printf '%s  %s\n' "$sha" "$tmp/bundle.mcpb" | sha256sum -c -
  "$PYTHON" -m zipfile -e "$tmp/bundle.mcpb" "$tmp/bundle"
  [[ -f "$tmp/bundle/server/server.py" ]] || fail 'The bundle is missing its MCP entry point.'
  mv -T "$tmp/bundle" "$ROOT/releases/$VERSION"
else
  printf 'Reusing existing bundle %s.\n' "$VERSION"
fi

step 3/5 'Install the local gateway'
install -m 600 "$SOURCE/gateway.py" "$ROOT/bin/gateway.py"
RUNTIME="$PYTHON"
if [[ "$OCR" == paddle ]]; then
  [[ -x "$ROOT/.venv/bin/python" ]] || "$PYTHON" -m venv "$ROOT/.venv"
  RUNTIME="$ROOT/.venv/bin/python"
  "$RUNTIME" -m pip install -r "$ROOT/releases/$VERSION/server/requirements.txt"
fi

step 4/5 'Prepare private config and create the first agent credential'
install -m 600 "$SOURCE/manage.py" "$ROOT/bin/manage.py"
install -m 600 "$SOURCE/smoke.py" "$ROOT/bin/smoke.py"
install -m 600 "$SOURCE/cli.py" "$ROOT/bin/cli.py"
for rel in AGENTS.md skills/rpa-sandbox-vps/SKILL.md; do
  if [[ ! -e "$ROOT/$rel" && ! -L "$ROOT/$rel" ]]; then install -m 600 "$SOURCE/$rel" "$ROOT/$rel"; fi
done
"$PYTHON" - "$ROOT" "$RUNTIME" "$VERSION" "$PORT" "$SWITCH_BUNDLE" "${ENGINE,,}" <<'PY'
import hashlib, json, os, pathlib, secrets, sys, tempfile
root=pathlib.Path(sys.argv[1])
config=root/"config/gateway.json"
bundle=root/"releases"/sys.argv[3]
if config.exists():
    if config.is_symlink() or config.stat().st_mode & 0o077:
        raise SystemExit("Existing gateway.json must be a private regular file.")
    if sys.argv[5] == "1":
        document=json.loads(config.read_text())
        if (any("isolated_root" in item for item in document["environments"].values())
                and not (bundle/"server/isolated.py").is_file()):
            raise SystemExit("The selected MCPB does not support existing isolated environments.")
        document["bundle"], document["python"] = str(bundle), sys.argv[2]
        temporary=None
        try:
            with tempfile.NamedTemporaryFile(mode="w",dir=config.parent,delete=False) as f:
                temporary=pathlib.Path(f.name)
                json.dump(document,f,indent=2)
                f.write("\n")
            os.replace(temporary,config)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
        print("Updated the MCPB selection without changing environments or credentials.")
    else:
        print("Keeping the existing gateway configuration and credentials.")
    sys.exit(0)

if not (bundle/"server/isolated.py").is_file():
    raise SystemExit("New installations require an isolated-mode-capable MCPB. Select a compatible --bundle-tag.")
profile = "agent-sandboxes"
label = "first-agent"
secret_file = root/"config"/(label+".token")
if any((root/"config").glob("*.token")):
    raise SystemExit("Found existing tokens but no gateway config; inspect config/ before retrying.")
token = secrets.token_urlsafe(32)
parent = root/"isolated"
isolated_root = parent/profile
if parent.is_symlink() or isolated_root.is_symlink():
    raise SystemExit("The isolated profile directory must not be a symlink.")
isolated_root.mkdir(mode=0o700,parents=True,exist_ok=True)
if isolated_root.stat().st_uid != os.getuid() or isolated_root.stat().st_mode & 0o077:
    raise SystemExit("The isolated profile directory must be private and owned by the service user.")
document={
    "port":int(sys.argv[4]), "allowed_origins":[],
    "python":sys.argv[2], "bundle":str(bundle),
    "tokens":{label:{"sha256":hashlib.sha256(token.encode()).hexdigest(),"environments":[profile]}},
    "environments":{profile:{"isolated_root":str(isolated_root),"isolated_engine":sys.argv[6]}},
}
with secret_file.open("x") as f:
    f.write(token+"\n")
try:
    with tempfile.NamedTemporaryFile(mode="w",dir=config.parent,delete=False) as f:
        json.dump(document,f,indent=2)
        f.write("\n")
    os.replace(f.name,config)
except BaseException:
    secret_file.unlink(missing_ok=True)
    raise
print("Created a private MCP profile and config/first-agent.token (not printed); no sandbox was created.")
PY
"$PYTHON" - "$ROOT" "$PYTHON" "$SERVICE_NAME" <<'PY'
import pathlib, shlex, sys
root=pathlib.Path(sys.argv[1])
for name,script in (("start","gateway.py"),("manage","manage.py")):
    out=root/"bin"/(name+".sh")
    line="#!/bin/sh\nexec "+shlex.join([sys.argv[2],str(root/"bin"/script),"--config",str(root/"config/gateway.json")])+' "$@"\n'
    out.write_text(line)
    out.chmod(0o700)
out=root/"bin/rpa-sandbox"
out.write_text("#!/bin/sh\nexec "+shlex.join([sys.argv[2],str(root/"bin/cli.py"),"--root",str(root),"--unit",sys.argv[3]])+' "$@"\n')
out.chmod(0o700)
PY
if [[ "$RPA_SKIP_PATH_LINK" != 1 ]]; then
  mkdir -p -- "$HOME/.local/bin"
  if [[ ! -e "$HOME/.local/bin/rpa-sandbox" && ! -L "$HOME/.local/bin/rpa-sandbox" ]]; then
    ln -s -- "$ROOT/bin/rpa-sandbox" "$HOME/.local/bin/rpa-sandbox"
  elif [[ "$(readlink "$HOME/.local/bin/rpa-sandbox" || :)" != "$ROOT/bin/rpa-sandbox" ]]; then
    printf 'Existing PATH command kept; use %q for this installation.\n' "$ROOT/bin/rpa-sandbox"
  fi
fi
step 5/5 'Start the user service by default and show the next steps'
if (( START_SERVICE )); then
  "$ROOT/bin/rpa-sandbox" service install
  systemctl --user enable --now "$SERVICE_NAME"
  for _ in 1 2 3 4 5; do
    if "$ROOT/bin/rpa-sandbox" doctor >/dev/null 2>&1; then break; fi
    sleep 1
  done
  "$ROOT/bin/rpa-sandbox" doctor
else
  printf 'User service not registered or started (--no-start).\n'
fi
CURRENT_PORT="$("$PYTHON" -c 'import json,sys; print(json.load(open(sys.argv[1]))["port"])' "$ROOT/config/gateway.json")"
printf 'CLI: %q help | status\n' "$ROOT/bin/rpa-sandbox"
"$PYTHON" - "$ROOT/config/gateway.json" <<'PY'
import json, pathlib, sys
path = pathlib.Path(sys.argv[1])
config = json.loads(path.read_text())
for name in config["environments"]:
    print(f"Local endpoint: http://127.0.0.1:{config['port']}/mcp/{name}")
for label in config["tokens"]:
    token = path.parent/(label+".token")
    if token.is_file() and not token.is_symlink():
        print(f"Agent bearer file: {token}")
PY
printf '\n'
printf 'Check existing Tailscale routes first:\n  tailscale serve status\n'
printf 'Optional; use an unused HTTPS port and keep this route tailnet-only:\n  sudo tailscale serve --bg --https=8443 http://127.0.0.1:%s\n' "$CURRENT_PORT"
printf 'Allow the printed .ts.net HTTPS origin in gateway settings before connecting. No Tailscale setting was changed.\n'
