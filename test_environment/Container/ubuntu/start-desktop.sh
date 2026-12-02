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
    # Xvfb has not started yet: probe Vulkan without a window-system surface.
    env -u DISPLAY -u WAYLAND_DISPLAY vulkaninfo --summary 2>/dev/null | grep -Eq 'PHYSICAL_DEVICE_TYPE_(INTEGRATED|DISCRETE)_GPU|Virtio-GPU Venus' || {
        echo 'No hardware Vulkan GPU available.' >&2; exit 1;
    }
fi
head -c 6 /dev/urandom | base64 > "$XDG_RUNTIME_DIR/vnc-password"
Xvfb "$DISPLAY" -screen 0 1920x1080x24 -dpi 96 -extension RANDR -nolisten tcp &
xpid=$!
until xdpyinfo >/dev/null 2>&1; do kill -0 "$xpid"; sleep 0.1; done
printf 'Xft.dpi: 96\n' | xrdb -merge
export GTK_IM_MODULE=fcitx QT_IM_MODULE=fcitx XMODIFIERS=@im=fcitx
profile_dir="${XDG_CONFIG_HOME:-$HOME/.config}/fcitx5"
mkdir -p "$profile_dir"
if [ ! -e "$profile_dir/profile" ]; then
    cat > "$profile_dir/profile" <<'PROFILE'
[Groups/0]
Name=Default
Default Layout=us
DefaultIM=hangul

[Groups/0/Items/0]
Name=keyboard-us

[Groups/0/Items/1]
Name=hangul

[GroupOrder]
0=Default
PROFILE
fi
# Use an explicit automation profile instead of changing Firefox's personal
# profile registry. This PATH belongs to the sandbox's XFCE session only.
managed_browser="$HOME/.local/share/rpa-sandbox"
managed_profile="$managed_browser/firefox-profile"
mkdir -p "$managed_profile" "$managed_browser/bin"
cat > "$managed_browser/bin/firefox" <<'LAUNCHER'
#!/bin/sh
# Explicit profile selection remains available for people using another profile.
for option in "$@"; do
    case "$option" in
        --profile|-profile|--profile=*|-profile=*|-P|-P?*|--ProfileManager|-ProfileManager)
            exec /usr/bin/firefox "$@" ;;
    esac
done
exec /usr/bin/firefox --profile "$HOME/.local/share/rpa-sandbox/firefox-profile" "$@"
LAUNCHER
chmod 700 "$managed_browser/bin/firefox"
export PATH="$managed_browser/bin:$PATH"
# Mozilla's automation tooling uses the same notification bypass; no
# acceptedVersion/date is fabricated. These preferences stay in this
# disposable sandbox profile, never in the host's Firefox installation.
cat > "$managed_profile/user.js" <<'PREFERENCES'
// Managed by RPA Sandbox. Personal Firefox profiles are left unchanged.
user_pref("browser.aboutwelcome.enabled", false);
user_pref("termsofuse.bypassNotification", true);
user_pref("datareporting.policy.firstRunURL", "");
user_pref("datareporting.policy.dataSubmissionEnabled", false);
user_pref("browser.shell.checkDefaultBrowser", false);
user_pref("startup.homepage_welcome_url", "");
user_pref("startup.homepage_welcome_url.additional", "");
user_pref("browser.startup.homepage_override.mstone", "ignore");
user_pref("browser.startup.homepage", "about:blank");
user_pref("browser.newtabpage.enabled", false);
user_pref("signon.rememberSignons", false);
user_pref("signon.autofillForms", false);
user_pref("signon.generation.enabled", false);
user_pref("browser.formfill.enable", false);
// Keep a constant content origin while typing URLs or moving the pointer.
user_pref("browser.fullscreen.autohide", false);
PREFERENCES
dbus-run-session -- sh -c 'fcitx5 -d && exec startxfce4' >&2 &
exec x11vnc -display "$DISPLAY" -rfbport 5900 -forever -shared -noxdamage -passwdfile "$XDG_RUNTIME_DIR/vnc-password"
