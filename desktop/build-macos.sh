#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
stage="$(mktemp -d)"
trap 'rm -r "$stage"' EXIT
contents="$stage/image/RPA Sandbox.app/Contents"
resources="$contents/Resources"
mkdir -p "$contents/MacOS" "$root/dist/desktop"
python3 "$root/desktop/packaging/stage.py" "$resources"
cp "$root/desktop/Info.plist" "$contents/"
cp "$root/desktop/rpa-sandbox" "$contents/MacOS/"
ln -s /Applications "$stage/image/Applications"
output="$root/dist/desktop/RPA-Sandbox-macOS.dmg"
hdiutil create -quiet -volname 'RPA Sandbox' -srcfolder "$stage/image" -format UDZO "$stage/RPA-Sandbox.dmg"
hdiutil verify "$stage/RPA-Sandbox.dmg" >/dev/null
mv "$stage/RPA-Sandbox.dmg" "$output"
echo "$output"
