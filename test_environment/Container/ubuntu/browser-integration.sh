#!/bin/sh
set -eu
umask 077
config_root="${XDG_CONFIG_HOME:-$HOME/.config}"
app='org.keepassxc.keepassxc_browser.json'

install_manifest() {
    directory=$1
    allowlist=$2
    mkdir -p "$directory"
    if [ ! -e "$directory/$app" ]; then
        printf '{"name":"org.keepassxc.keepassxc_browser","description":"KeePassXC browser integration","path":"/usr/bin/keepassxc-proxy","type":"stdio",%s}\n' "$allowlist" > "$directory/$app"
    fi
}

if command -v firefox >/dev/null 2>&1; then
    install_manifest "$HOME/.mozilla/native-messaging-hosts" '"allowed_extensions":["keepassxc-browser@keepassxc.org"]'
fi

chromium_allowlist='"allowed_origins":["chrome-extension://oboonakemofpalcgghocfoadofidjkkk/"]'
if command -v chromium >/dev/null 2>&1; then
    install_manifest "$config_root/chromium/NativeMessagingHosts" "$chromium_allowlist"
fi
if command -v google-chrome >/dev/null 2>&1 || command -v google-chrome-stable >/dev/null 2>&1; then
    install_manifest "$config_root/google-chrome/NativeMessagingHosts" "$chromium_allowlist"
fi
if command -v brave-browser >/dev/null 2>&1; then
    install_manifest "$config_root/BraveSoftware/Brave-Browser/NativeMessagingHosts" "$chromium_allowlist"
fi
