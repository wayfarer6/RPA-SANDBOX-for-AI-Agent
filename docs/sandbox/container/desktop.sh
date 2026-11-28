#!/bin/sh
set -eu
password_file="$HOME/vnc/passwd"
test -s "$password_file" || { echo 'Initialize the VNC password volume first.' >&2; exit 1; }
# This container owns display :1. A hard stop can leave its X lock in the writable layer.
rm -f /tmp/.X1-lock /tmp/.X11-unix/X1
Xtigervnc :1 -geometry 1920x1080 -depth 24 -rfbport 5901 -localhost no \
    -SecurityTypes VncAuth -PasswordFile "$password_file" -nolisten tcp -noreset -s 0 &
server=$!
trap 'kill "$server" 2>/dev/null || true; wait "$server" || true; exit 0' TERM INT
for attempt in $(seq 1 50); do
    if xset q >/dev/null 2>&1; then break; fi
    sleep 0.1
done
xset q >/dev/null
xset s off
dbus-run-session -- sh -c 'openbox & xterm -geometry 85x24+20+20 & exec firefox-esr about:blank' &
wait "$server"
