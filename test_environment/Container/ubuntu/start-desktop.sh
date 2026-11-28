#!/bin/sh
set -eu
umask 077
export XDG_CURRENT_DESKTOP=XFCE XDG_SESSION_DESKTOP=xfce DESKTOP_SESSION=xfce
export XDG_RUNTIME_DIR="/tmp/runtime-$(id -u)" GDK_SCALE=1 GDK_DPI_SCALE=1 QT_SCALE_FACTOR=1
mkdir -p "$XDG_RUNTIME_DIR"
test -w "$HOME" || { echo "Ubuntu home is not writable. Check the workspace volume permissions." >&2; exit 1; }
if [ "${RPA_GPU:-cpu}" = nvidia ]; then
    nvidia-smi -L | grep -q 'GPU 0:' || { echo 'No NVIDIA GPU available.' >&2; exit 1; }
elif [ "${RPA_GPU:-cpu}" = mesa ]; then
    vulkaninfo --summary 2>/dev/null | grep -Eq 'PHYSICAL_DEVICE_TYPE_(INTEGRATED|DISCRETE)_GPU|Virtio-GPU Venus' || {
        echo 'No hardware Vulkan GPU available.' >&2; exit 1;
    }
fi
head -c 6 /dev/urandom | base64 > "$XDG_RUNTIME_DIR/vnc-password"
Xvfb "$DISPLAY" -screen 0 1920x1080x24 -dpi 96 -extension RANDR -nolisten tcp &
xpid=$!
until xdpyinfo >/dev/null 2>&1; do kill -0 "$xpid"; sleep 0.1; done
printf 'Xft.dpi: 96\n' | xrdb -merge
dbus-run-session -- startxfce4 >&2 &
exec x11vnc -display "$DISPLAY" -rfbport 5900 -forever -shared -noxdamage -passwdfile "$XDG_RUNTIME_DIR/vnc-password"
