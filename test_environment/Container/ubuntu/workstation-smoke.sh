#!/usr/bin/env bash
set -euo pipefail
engine=${RPA_SMOKE_ENGINE:-podman}
id=$("$engine" run --detach --shm-size 512m -p 127.0.0.1::5900 "$1")
trap '"$engine" logs --tail=35 "$id" >&2 || true; "$engine" rm -f "$id" >/dev/null' EXIT
port=$("$engine" port "$id" 5900/tcp)
[[ "$port" =~ ^127\.0\.0\.1:[0-9]+$ ]]
for _ in {1..35}; do
  if "$engine" exec "$id" sh -ec 'pgrep -x xfdesktop >/dev/null; pgrep -x xfce4-panel >/dev/null; pgrep -x x11vnc >/dev/null'; then
    break
  fi
  sleep 2
done
sleep 3
"$engine" exec "$id" sh -ec '
  . /etc/os-release; test "$VERSION_ID" = 26.04
  pgrep -x xfdesktop >/dev/null
  pgrep -x xfce4-panel >/dev/null
  test -s /usr/share/backgrounds/rpa-workstation.png
  test -d "$HOME/RPA Exchange"
  test -d "$HOME/Desktop/RPA Exchange"
  test -x "$HOME/Desktop/RPA Password Vault.desktop"
  test -x "$HOME/Desktop/Flameshot.desktop"
  test -x "$HOME/Desktop/OBS Studio.desktop"
  test ! -e "$HOME/Desktop/Screenshot.desktop"
  flameshot --version
  obs --version
  test -x "$HOME/Desktop/VSCodium.desktop"
  codium --version
  test "$(find "$HOME/Desktop" -name "*.desktop" | wc -l)" -ge 13
  xdpyinfo | grep -q "dimensions:.*1920x1080"
  chromium --version
  keepassxc --version
'
python3 - "${port##*:}" <<'PYTHON'
import socket
import sys
with socket.create_connection(("127.0.0.1", int(sys.argv[1])), timeout=5) as conn:
    reader = conn.makefile("rb")
    assert reader.read(12) == b"RFB 003.008\n"
    conn.sendall(b"RFB 003.008\n")
    methods = reader.read(reader.read(1)[0])
    assert 2 in methods and 1 not in methods, methods
PYTHON
echo 'Workstation and password-protected desktop listener passed.'
