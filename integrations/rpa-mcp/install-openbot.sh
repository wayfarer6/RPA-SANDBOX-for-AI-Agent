#!/bin/sh
# Install a personal stdio server without a network listener.
set -eu
umask 077
src=$(CDPATH= cd "$(dirname "$0")" && pwd)
root=$(dirname "$(dirname "$src")")
base="$HOME/.local/share/rpa-sandbox"
bin="$HOME/.local/bin/rpa-sandbox-mcp"
if [ -e "$bin" ] || [ -L "$bin" ]; then
  echo "Launcher already exists at $bin. Review it before replacing it." >&2
  exit 1
fi
mkdir -p "$base/recordings" "$(dirname "$bin")"
bundle=$(mktemp -d "$base/bundle.XXXXXXXX")
server="$bundle/server"
mkdir "$server"
cp -R "$src/skills" "$bundle/"
cp "$src"/*.py "$root"/sample-rpa/gui_recorder-v7.py "$root"/sample-rpa/apple_vision.py "$root"/sample-rpa/apple_vision.swift "$root/requirements.txt" "$server/"
cp -R "$root/test_environment/Container/ubuntu" "$server/sandbox"
cat > "$bin" <<SCRIPT
#!/bin/sh
set -eu
export RPA_RECORDINGS_DIR="\${RPA_RECORDINGS_DIR:-\$HOME/.local/share/rpa-sandbox/recordings}"
python=python3
if [ -x "\$HOME/.local/share/rpa-sandbox/web-env/bin/python" ]; then
  python="\$HOME/.local/share/rpa-sandbox/web-env/bin/python"
fi
exec "\$python" "\$HOME/.local/share/rpa-sandbox/$(basename "$bundle")/server/server.py"
SCRIPT
chmod 700 "$bin"
printf 'Installed %s\n' "$bin"
