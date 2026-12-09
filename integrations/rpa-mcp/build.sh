#!/usr/bin/env bash
set -euo pipefail

source_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root="$(cd "$source_dir/../.." && pwd)"
stage="$(mktemp -d)"
trap 'rm -rf "$stage"' EXIT
mkdir -p "$stage/bundle/server" "$stage/extension/server" "$root/dist"
cp "$source_dir/media/icon.png" "$stage/bundle/icon.png"
cp "$source_dir/manifest.json" "$stage/bundle/"
cp "$source_dir/server.py" "$source_dir/shared_worker.py" "$source_dir/authoring.py" "$source_dir/collection_store.py" "$source_dir/pipelines.py" "$source_dir/replay_runtime.py" "$source_dir/vnc_profile.py" "$source_dir/ocr_runtime.py" "$root/sample-rpa/gui_recorder-v7.py" "$root/sample-rpa/apple_vision.py" "$root/sample-rpa/apple_vision.swift" "$source_dir/record.py" "$stage/bundle/server/"
cp "$source_dir/server.py" "$source_dir/shared_worker.py" "$source_dir/authoring.py" "$source_dir/collection_store.py" "$source_dir/pipelines.py" "$source_dir/replay_runtime.py" "$source_dir/vnc_profile.py" "$source_dir/ocr_runtime.py" "$source_dir/record.py" "$root/sample-rpa/gui_recorder-v7.py" "$root/sample-rpa/apple_vision.py" "$root/sample-rpa/apple_vision.swift" "$stage/extension/server/"
cp "$source_dir/package.json" "$source_dir/extension.js" "$source_dir/setup.js" "$source_dir/ocr.js" "$source_dir/recording.js" "$source_dir/run_history.js" "$source_dir/README.md" "$stage/extension/"
cp -R "$source_dir/media" "$source_dir/skills" "$stage/extension/"

for dest in "$stage/bundle/server" "$stage/extension/server"; do
    cp "$source_dir/sandbox_runtime.py" "$source_dir/human_control.py" "$source_dir/isolated.py" "$source_dir/isolated_viewer.py" "$source_dir/viewer_files.py" "$source_dir/guest_dev_runner.py" "$source_dir/python_environment.py" "$source_dir/broker.py" "$source_dir/ocr_service.py" "$source_dir/multiview.py" "$source_dir/multiview_ui.py" "$source_dir/editor_recorder.py" "$root/requirements.txt" "$dest/"
    mkdir -p "$dest/sandbox"
    cp "$root/test_environment/Container/ubuntu/"{Containerfile,Containerfile.macos,compose.yml,start-desktop.sh,workstation-wallpaper.svg,rpa-glycin-bwrap,browser-integration.sh,firefox-keepassxc-policies.json} "$dest/sandbox/"
done
cp "$source_dir/recorder_studio.py" "$source_dir/recorder_studio_ui.py" "$stage/extension/server/"
cp "$source_dir/sandbox.js" "$source_dir/workspaces.js" "$source_dir/isolated_sandboxes.js" "$stage/extension/"

cp "$root/LICENSE" "$root/THIRD_PARTY_NOTICES.md" "$stage/extension/"

if [[ "${1:-}" != "--vsix-only" ]]; then
    cp -R "$source_dir/skills" "$stage/bundle/"
    cp "$root/LICENSE" "$root/THIRD_PARTY_NOTICES.md" "$stage/bundle/"
    npx --yes @anthropic-ai/mcpb@2.1.2 validate "$stage/bundle/manifest.json"
    npx --yes @anthropic-ai/mcpb@2.1.2 pack "$stage/bundle" "$root/dist/rpa-sandbox.mcpb"
fi
(
    cd "$stage/extension"
    npx --yes @vscode/vsce@4.1.1 package --no-dependencies \
        --out "$root/dist/rpa-sandbox.vsix"
)
