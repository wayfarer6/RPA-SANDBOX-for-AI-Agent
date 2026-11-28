#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
stage="$(mktemp -d)"
trap 'rm -r "$stage"' EXIT
app="$stage/RPA-Sandbox.AppDir"
python3 "$root/desktop/packaging/stage.py" "$app/usr/share/rpa-sandbox"
cp "$root/desktop/packaging/"{AppRun,rpa-sandbox.desktop} "$app/"
mkdir -p "$app/usr/share/icons/hicolor/128x128/apps"
cp "$app/usr/share/rpa-sandbox/icon.png" "$app/usr/share/icons/hicolor/128x128/apps/rpa-sandbox.png"
cp "$app/usr/share/rpa-sandbox/icon.png" "$app/rpa-sandbox.png"
cd "$stage"
fetch() {
    local auth=()
    if [[ -n "${GH_TOKEN:-}" ]]; then
        auth=(-H "Authorization: Bearer $GH_TOKEN")
    fi
    curl -fsSL --retry 3 "${auth[@]}" -H 'Accept: application/octet-stream' "$1" -o "$2"
    echo "$3  $2" | sha256sum -c -
}
fetch https://api.github.com/repos/AppImage/appimagetool/releases/assets/715388534 appimagetool e8c1169c4af66c3184d7ee110713d4be04befe671fa358e2c1591ee840553b03
fetch https://api.github.com/repos/AppImage/type2-runtime/releases/assets/657374641 runtime 617aa77314d57c8b8e4fae9c3f0b35af7b30d5529cb69e98f64f92510ed98a46
chmod +x appimagetool
mkdir -p "$root/dist/desktop"
ARCH=x86_64 ./appimagetool --appimage-extract-and-run --runtime-file runtime "$app" "$root/dist/desktop/RPA-Sandbox-linux-x86_64.AppImage"
