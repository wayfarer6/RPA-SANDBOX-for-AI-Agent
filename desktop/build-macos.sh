#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
stage="$(mktemp -d)"
trap 'rm -r "$stage"' EXIT
contents="$stage/image/RPA Sandbox.app/Contents"
resources="$contents/Resources"
mkdir -p "$contents/MacOS" "$root/dist/desktop"
python3 "$root/desktop/packaging/stage.py" "$resources"
icons="$stage/RPA-Sandbox.iconset"
mkdir "$icons"
for size in 16 32 128 256 512; do
    sips -z "$size" "$size" "$resources/icon.png" --out "$icons/icon_${size}x${size}.png" >/dev/null
    double=$((size * 2))
    sips -z "$double" "$double" "$resources/icon.png" --out "$icons/icon_${size}x${size}@2x.png" >/dev/null
done
iconutil -c icns "$icons" -o "$resources/RPA-Sandbox.icns"
cp "$root/desktop/Info.plist" "$contents/"
cp "$root/desktop/rpa-sandbox" "$contents/MacOS/"
ln -s /Applications "$stage/image/Applications"
output="$root/dist/desktop/RPA-Sandbox-macOS.dmg"
hdiutil create -quiet -volname 'RPA Sandbox' -srcfolder "$stage/image" -format UDZO "$stage/RPA-Sandbox.dmg"
hdiutil verify "$stage/RPA-Sandbox.dmg" >/dev/null
mv "$stage/RPA-Sandbox.dmg" "$output"
echo "$output"
