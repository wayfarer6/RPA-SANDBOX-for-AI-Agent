#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/../.." && pwd)"
test "$(uname -m)" = x86_64
stage="$(mktemp -d)"
trap 'rm -rf -- "$stage"' EXIT
app="$stage/RPA-Sandbox.AppDir"
node "$here/package-desktop.cjs" "$app"
cp "$here/linux-AppRun" "$app/AppRun"
cp "$root/desktop/packaging/rpa-sandbox.desktop" "$app/rpa-sandbox.desktop"
cp "$app/resources/icon.png" "$app/rpa-sandbox.png"
chmod +x "$app/AppRun"
cd "$stage"
fetch() {
    local auth=()
    if [[ -n "${GH_TOKEN:-}" ]]; then auth=(-H "Authorization: Bearer $GH_TOKEN"); fi
    curl "${auth[@]}" -fsSL --retry 3 -H "Accept: application/octet-stream" "$1" -o "$2"
    echo "$3  $2" | sha256sum -c -
}
fetch https://api.github.com/repos/AppImage/appimagetool/releases/assets/715388534 appimagetool e8c1169c4af66c3184d7ee110713d4be04befe671fa358e2c1591ee840553b03
fetch https://api.github.com/repos/AppImage/type2-runtime/releases/assets/657374641 runtime 617aa77314d57c8b8e4fae9c3f0b35af7b30d5529cb69e98f64f92510ed98a46
chmod +x appimagetool
mkdir -p "$root/dist/electron"
ARCH=x86_64 ./appimagetool --appimage-extract-and-run --runtime-file runtime "$app" "$root/dist/electron/RPA-Sandbox-linux-x86_64.AppImage"
