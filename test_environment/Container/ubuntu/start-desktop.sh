#!/bin/sh
set -eu
umask 077
export XDG_CURRENT_DESKTOP=XFCE XDG_SESSION_DESKTOP=xfce DESKTOP_SESSION=xfce XDG_SESSION_TYPE=x11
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
# Seed the Mint-style panel only for new XFCE profiles. Do not overwrite user layouts.
config_root="${XDG_CONFIG_HOME:-$HOME/.config}"
xfce_config="$config_root/xfce4/xfconf/xfce-perchannel-xml"
panel_config="$config_root/xfce4/panel"
if [ ! -e "$xfce_config/xfce4-panel.xml" ]; then
    mkdir -p "$xfce_config" "$panel_config"
    for plugin in 2 3 4 9; do mkdir -p "$panel_config/launcher-$plugin"; done
    cat > "$panel_config/launcher-2/rpa-files.desktop" <<'DESKTOP'
[Desktop Entry]
Type=Application
Name=Files
Exec=thunar
Icon=folder
Terminal=false
DESKTOP
    cat > "$panel_config/launcher-3/rpa-browser.desktop" <<'DESKTOP'
[Desktop Entry]
Type=Application
Name=Chromium
Exec=chromium --no-first-run --no-default-browser-check
Icon=chromium
Terminal=false
DESKTOP
    cat > "$panel_config/launcher-4/rpa-office.desktop" <<'DESKTOP'
[Desktop Entry]
Type=Application
Name=LibreOffice Writer
Exec=libreoffice --writer
Icon=libreoffice-writer
Terminal=false
DESKTOP
    cat > "$panel_config/launcher-9/rpa-notes.desktop" <<'DESKTOP'
[Desktop Entry]
Type=Application
Name=Mousepad
Exec=mousepad
Icon=org.xfce.mousepad
Terminal=false
DESKTOP
    cat > "$panel_config/whiskermenu-1.rc" <<'WHISKER'
button-title=Menu
button-icon=start-here
show-button-title=true
show-button-icon=true
WHISKER
    cat > "$xfce_config/xfce4-panel.xml" <<'PANEL'
<?xml version="1.0" encoding="UTF-8"?>
<channel name="xfce4-panel" version="1.0">
  <property name="configver" type="int" value="2"/>
  <property name="panels" type="array">
    <value type="int" value="1"/>
    <property name="dark-mode" type="bool" value="true"/>
    <property name="panel-1" type="empty">
      <property name="position" type="string" value="p=8;x=0;y=0"/>
      <property name="position-locked" type="bool" value="true"/>
      <property name="length" type="uint" value="100"/>
      <property name="length-adjust" type="bool" value="false"/>
      <property name="size" type="uint" value="52"/>
      <property name="icon-size" type="uint" value="36"/>
      <property name="nrows" type="uint" value="1"/>
      <property name="plugin-ids" type="array">
        <value type="int" value="1"/><value type="int" value="2"/>
        <value type="int" value="3"/><value type="int" value="4"/>
        <value type="int" value="9"/>
        <value type="int" value="5"/><value type="int" value="6"/>
        <value type="int" value="7"/><value type="int" value="8"/>
      </property>
    </property>
  </property>
  <property name="plugins" type="empty">
    <property name="plugin-1" type="string" value="whiskermenu"/>
    <property name="plugin-2" type="string" value="launcher">
      <property name="items" type="array"><value type="string" value="rpa-files.desktop"/></property>
    </property>
    <property name="plugin-3" type="string" value="launcher">
      <property name="items" type="array"><value type="string" value="rpa-browser.desktop"/></property>
    </property>
    <property name="plugin-4" type="string" value="launcher">
      <property name="items" type="array"><value type="string" value="rpa-office.desktop"/></property>
    </property>
    <property name="plugin-9" type="string" value="launcher">
      <property name="items" type="array"><value type="string" value="rpa-notes.desktop"/></property>
    </property>
    <property name="plugin-5" type="string" value="tasklist"/>
    <property name="plugin-6" type="string" value="separator">
      <property name="expand" type="bool" value="true"/>
      <property name="style" type="uint" value="0"/>
    </property>
    <property name="plugin-7" type="string" value="systray"/>
    <property name="plugin-8" type="string" value="clock">
      <property name="mode" type="uint" value="2"/>
      <property name="digital-format" type="string" value="%H:%M"/>
    </property>
  </property>
</channel>
PANEL
fi
# Appearance defaults for new profiles. Leave personal XFCE settings alone.
mkdir -p "$xfce_config" "$config_root/xfce4/terminal"
if [ ! -e "$xfce_config/xsettings.xml" ]; then
    cat > "$xfce_config/xsettings.xml" <<'XSETTINGS'
<?xml version="1.0" encoding="UTF-8"?>
<channel name="xsettings" version="1.0">
  <property name="Net" type="empty">
    <property name="ThemeName" type="string" value="Greybird-dark"/>
    <property name="IconThemeName" type="string" value="Papirus-Dark"/>
  </property>
  <property name="Gtk" type="empty">
    <property name="FontName" type="string" value="NanumGothic 11"/>
    <property name="MonospaceFontName" type="string" value="NanumGothicCoding 11"/>
  </property>
</channel>
XSETTINGS
fi
if [ ! -e "$xfce_config/xfwm4.xml" ]; then
    cat > "$xfce_config/xfwm4.xml" <<'XFWM'
<?xml version="1.0" encoding="UTF-8"?>
<channel name="xfwm4" version="1.0">
  <property name="general" type="empty">
    <property name="title_font" type="string" value="NanumGothic Bold 11"/>
  </property>
</channel>
XFWM
fi
if [ ! -e "$xfce_config/xfce4-desktop.xml" ]; then
    cat > "$xfce_config/xfce4-desktop.xml" <<'DESKTOP_ICONS'
<?xml version="1.0" encoding="UTF-8"?>
<channel name="xfce4-desktop" version="1.0">
  <property name="backdrop" type="empty">
    <property name="single-workspace-mode" type="bool" value="true"/>
    <property name="single-workspace-number" type="int" value="0"/>
    <property name="screen0" type="empty">
      <property name="monitor0" type="empty">
        <property name="workspace0" type="empty">
          <property name="image-style" type="int" value="5"/>
          <property name="last-image" type="string" value="/usr/share/backgrounds/rpa-workstation.png"/>
        </property>
      </property>
      <property name="monitordefault" type="empty">
        <property name="workspace0" type="empty">
          <property name="image-style" type="int" value="5"/>
          <property name="last-image" type="string" value="/usr/share/backgrounds/rpa-workstation.png"/>
        </property>
      </property>
      <property name="monitorscreen" type="empty">
        <property name="workspace0" type="empty">
          <property name="image-style" type="int" value="5"/>
          <property name="last-image" type="string" value="/usr/share/backgrounds/rpa-workstation.png"/>
        </property>
      </property>
      <property name="monitorUnknown-1" type="empty">
        <property name="workspace0" type="empty">
          <property name="image-style" type="int" value="5"/>
          <property name="last-image" type="string" value="/usr/share/backgrounds/rpa-workstation.png"/>
        </property>
      </property>
    </property>
  </property>
  <property name="desktop-icons" type="empty">
    <property name="icon-size" type="uint" value="56"/>
    <property name="file-icons" type="empty">
      <property name="show-filesystem" type="bool" value="false"/>
      <property name="show-home" type="bool" value="true"/>
      <property name="show-trash" type="bool" value="true"/>
    </property>
  </property>
</channel>
DESKTOP_ICONS
fi
if [ ! -e "$config_root/xfce4/terminal/terminalrc" ]; then
    cat > "$config_root/xfce4/terminal/terminalrc" <<'TERMINAL'
[Configuration]
FontName=NanumGothicCoding 12
TERMINAL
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
# Chromium is the default for new profiles; keep personal associations on upgrades.
if [ ! -e "$config_root/mimeapps.list" ]; then
    cat > "$config_root/mimeapps.list" <<'MIME'
[Default Applications]
text/html=chromium.desktop;
application/xhtml+xml=chromium.desktop;
x-scheme-handler/http=chromium.desktop;
x-scheme-handler/https=chromium.desktop;
MIME
fi
mkdir -p "$config_root/chromium/NativeMessagingHosts" "$config_root/keepassxc"
manifest="$config_root/chromium/NativeMessagingHosts/org.keepassxc.keepassxc_browser.json"
if [ ! -e "$manifest" ]; then
    cat > "$manifest" <<'NATIVE'
{"name":"org.keepassxc.keepassxc_browser","description":"KeePassXC browser integration","path":"/usr/bin/keepassxc-proxy","type":"stdio","allowed_origins":["chrome-extension://oboonakemofpalcgghocfoadofidjkkk/"]}
NATIVE
fi
if [ ! -e "$config_root/keepassxc/keepassxc.ini" ]; then
    cat > "$config_root/keepassxc/keepassxc.ini" <<'KEEPASS'
[Browser]
Enabled=true
AlwaysAllowAccess=false
AlwaysAllowUpdate=false
KEEPASS
fi
cat > "$managed_browser/bin/rpa-password-vault" <<'VAULT'
#!/bin/sh
set -eu
umask 077
base="$HOME/.local/share/rpa-sandbox/vault"
vault="$base/RPA-Sandbox.kdbx"
mkdir -p "$base"
if [ ! -e "$vault" ]; then
    if [ "${1:-}" != "--create" ]; then
        exec xfce4-terminal --disable-server --hold --execute "$0" --create
    fi
    echo "Choose a new master password for this sandbox. No default password is stored."
    scratch=$(mktemp -d "$base/.new-vault.XXXXXX")
    trap 'rm -rf -- "$scratch"' EXIT
    keepassxc-cli db-create --set-password "$scratch/RPA-Sandbox.kdbx"
    chmod 600 "$scratch/RPA-Sandbox.kdbx"
    ln -- "$scratch/RPA-Sandbox.kdbx" "$vault"
    rm -rf -- "$scratch"
    trap - EXIT
fi
exec keepassxc "$vault"
VAULT
chmod 700 "$managed_browser/bin/rpa-password-vault"
mkdir -p "$HOME/.local/share/applications"
if [ ! -e "$HOME/.local/share/applications/rpa-password-vault.desktop" ]; then
    cat > "$HOME/.local/share/applications/rpa-password-vault.desktop" <<'VAULT_MENU'
[Desktop Entry]
Type=Application
Name=RPA Password Vault
Comment=Create or open your sandbox database
Exec=rpa-password-vault
Icon=keepassxc
Terminal=false
Categories=Utility;Security;
VAULT_MENU
fi
# Migrate only shortcuts generated by the previous image; keep edited ones.
menu="$HOME/.local/share/applications/rpa-password-vault.desktop"
desktop_dir="$(xdg-user-dir DESKTOP 2>/dev/null || true)"
case "$desktop_dir" in "$HOME/"*) ;; *) desktop_dir="$HOME/Desktop";; esac
vault_link="$desktop_dir/RPA Password Vault.desktop"
if [ -f "$menu" ] && [ ! -L "$menu" ] &&
   grep -Fxq 'Exec=xfce4-terminal --disable-server --execute rpa-password-vault' "$menu"; then
    sed -i 's|^Exec=xfce4-terminal --disable-server --execute rpa-password-vault$|Exec=rpa-password-vault|' "$menu"
    chmod u+x "$menu"
fi
if [ -f "$vault_link" ] && [ ! -L "$vault_link" ] &&
   grep -Fxq "Exec=xfce4-terminal --disable-server --execute $managed_browser/bin/rpa-password-vault" "$vault_link"; then
    sed -i 's|^Exec=xfce4-terminal --disable-server --execute \(.*rpa-password-vault\)$|Exec=\1|' "$vault_link"
fi
if [ -f "$vault_link" ] && [ ! -L "$vault_link" ] &&
   grep -Fxq "Exec=$managed_browser/bin/rpa-password-vault" "$vault_link"; then
    chmod u+x "$vault_link"
fi
cat > "$managed_browser/bin/rpa-desktop-shortcuts" <<'RPA_SHORTCUTS'
#!/bin/sh
set -eu
umask 077
appbin="$HOME/.local/share/rpa-sandbox/bin"
dir="$(xdg-user-dir DESKTOP 2>/dev/null || true)"
case "$dir" in "$HOME/"*) ;; *) dir="$HOME/Desktop";; esac
mkdir -p "$appbin" "$dir" "$HOME/RPA Exchange"
# Use a folder link instead of running a .desktop helper from a mounted home.
exchange="$dir/RPA Exchange"
legacy="$exchange.desktop"
if [ ! -e "$exchange" ] && [ ! -L "$exchange" ]; then
    ln -s "$HOME/RPA Exchange" "$exchange"
fi
if [ -L "$exchange" ] && [ "$(readlink "$exchange")" = "$HOME/RPA Exchange" ] &&
   [ -f "$legacy" ] && [ ! -L "$legacy" ] &&
   grep -Fxq "Exec=$appbin/rpa-open-exchange" "$legacy"; then
    rm -- "$legacy"
fi
flag="$HOME/.local/share/rpa-sandbox/desktop-shortcuts-v1"
shortcuts() {
    file="$dir/$1.desktop"
    [ ! -e "$file" ] && [ ! -L "$file" ] || return 0
    (
        set -C
        printf '[Desktop Entry]\nVersion=1.0\nType=Application\nName=%s\nExec=%s\nIcon=%s\nTerminal=%s\n' "$2" "$3" "$4" "$5" > "$file"
    )
    chmod 755 "$file"
}
# Add these to existing desktops without replacing any customized shortcut.
shortcuts 'Flameshot' 'Flameshot' 'flameshot gui' 'org.flameshot.Flameshot' false
old_screenshot="$dir/Screenshot.desktop"
if [ -f "$old_screenshot" ] && [ ! -L "$old_screenshot" ] &&
   grep -Fxq 'Exec=xfce4-screenshooter' "$old_screenshot"; then
    rm -- "$old_screenshot"
fi
shortcuts 'OBS Studio' 'OBS Studio' 'obs' 'com.obsproject.Studio' false
shortcuts 'VSCodium' 'VSCodium' 'codium' 'vscodium' false
[ ! -e "$flag" ] || exit 0
shortcuts 'Chromium' 'Chromium' 'chromium --no-first-run --no-default-browser-check' 'chromium' false
shortcuts 'LibreOffice' 'LibreOffice' 'libreoffice' 'libreoffice-startcenter' false
shortcuts 'Evolution' 'Evolution Mail & Calendar' 'evolution' 'org.gnome.Evolution' false
shortcuts 'Mousepad' 'Mousepad Notes' 'mousepad' 'org.xfce.mousepad' false
shortcuts 'PDF Viewer' 'PDF Viewer' 'evince' 'org.gnome.Evince' false
shortcuts 'Images' 'Image Viewer' 'ristretto' 'org.xfce.ristretto' false
shortcuts 'Archives' 'Archive Manager' 'xarchiver' 'xarchiver' false
shortcuts 'GIMP' 'GIMP' 'gimp' 'gimp' false
shortcuts 'VLC' 'VLC media player' 'vlc' 'vlc' false
shortcuts 'Vim' 'Vim' 'vim' 'gvim' true
shortcuts 'Firefox' 'Firefox' 'firefox' 'firefox' false
shortcuts 'RPA Password Vault' 'RPA Password Vault' "$appbin/rpa-password-vault" 'keepassxc' false
: > "$flag"
RPA_SHORTCUTS
chmod 700 "$managed_browser/bin/rpa-desktop-shortcuts"
"$managed_browser/bin/rpa-desktop-shortcuts"
export XDG_CACHE_HOME="$XDG_RUNTIME_DIR/cache"
mkdir -p "$XDG_CACHE_HOME"
# Keep Glycin sandboxed, but avoid mounting nested devpts in a container.
export PATH="/usr/local/libexec/rpa-glycin:$PATH"
dbus-run-session -- sh -c 'fcitx5 -d && exec startxfce4' >&2 &
desktop_pid=$!
vnc_pid=
cleanup() {
    if [ -n "$vnc_pid" ]; then kill "$vnc_pid" 2>/dev/null || true; fi
    kill "$desktop_pid" "$xpid" 2>/dev/null || true
}
trap cleanup EXIT
trap 'exit 0' INT TERM
# Xvfb becomes available before the XFCE desktop. Do not expose its blank
# framebuffer as a ready session. Match the real desktop window, not the tiny
# hidden window which xfdesktop uses to own the desktop manager selection.
desktop_ready() {
    window=$(xwininfo -root -tree 2>/dev/null |
        awk '/"xfdesktop" "Xfdesktop"/ && /1920x1080/ {print $1; exit}')
    [ -n "$window" ] &&
        xwininfo -id "$window" 2>/dev/null | grep -q 'Map State: IsViewable' &&
        pgrep -x xfce4-panel >/dev/null
}
ready=0
for attempt in $(seq 1 90); do
    if ! kill -0 "$desktop_pid" 2>/dev/null || ! kill -0 "$xpid" 2>/dev/null; then
        break
    fi
    if desktop_ready; then ready=1; break; fi
    sleep 0.5
done
if [ "$ready" -ne 1 ]; then
    echo "XFCE desktop and panel did not become ready; VNC was not started." >&2
    exit 1
fi
# Give the newly mapped desktop a paint cycle before the first RFB connection.
sleep 0.5
x11vnc -display "$DISPLAY" -rfbport 5900 -forever -shared -noxdamage -passwdfile "$XDG_RUNTIME_DIR/vnc-password" &
vnc_pid=$!
while kill -0 "$desktop_pid" 2>/dev/null && kill -0 "$vnc_pid" 2>/dev/null && kill -0 "$xpid" 2>/dev/null; do
    sleep 1
done
echo "The XFCE, Xvfb, or VNC process exited. Refusing to leave a black VNC session." >&2
exit 1
