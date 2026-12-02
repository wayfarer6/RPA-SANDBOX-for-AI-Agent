# RPA Sandbox Workstation test notes

This preview retains the existing RFB/noVNC transport. It does not mount production data or use an existing user vault. New Xfce profiles get a single bottom panel; existing layouts are not overwritten.

- **Mac browser:** open the loopback test viewer. **Files** can access only the mounted sandbox's **RPA Exchange** folder; no uploads go to other sandboxes. In the local Recorder sidebar, open **Files** to upload or download without leaving the recording view.
- **Browser inside the sandbox:** Chromium is the new default; Firefox remains installed. Chromium installs the official KeePassXC-Browser extension on first use when the Web Store is reachable. The managed passkeys setting is enabled, but an actual passkey still needs an explicitly approved database pairing.
- **Disposable demo vault only:** open **RPA Password Vault** from Menu. The empty demo `RPA-Sandbox.kdbx` uses the initial password **`password123!`**. Change it in KeePassXC before adding any credentials, and don't reuse it anywhere. The image does not embed the demo database, its password, browser pairing or a passkey.
- For a normal sandbox, **RPA Password Vault** prompts for a new master password before creating an empty database. Automatic per-sandbox credential rotation and secret-manager delivery are not part of this preview.

## GitHub Packages

The [workstation package](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/pkgs/container/rpa-sandbox-workstation) is separate from the MCP server image. The CI workflow tests each CPU image on native Linux and then publishes a shared `main` tag and a reproducible `sha-<commit>` tag. Docker and Podman select Linux amd64 or arm64 automatically, including on Apple Silicon with a Linux VM.

```sh
podman pull ghcr.io/wayfarer6/rpa-sandbox-workstation:main
# or: docker pull ghcr.io/wayfarer6/rpa-sandbox-workstation:main
```

Use the RPA Sandbox viewer to connect. Do not expose the bare VNC port to the internet. In the opt-in local MCP viewer, enable `RPA_VIEWER_FILES=1` to show **Files** in the right sidebar (`RPA_VIEWER_PORT` must also be configured). **Sidebar** and **Full screen** still work with file exchange disabled. For recording and transfers in the same tab, open the local recorder web view against a running managed workspace. Expand **Files**, then choose or drop a file and click **Upload**. For a file created inside the sandbox, save it in **Home → RPA Exchange**, select **Refresh**, and click **Download**. The recorder does not offer transfers for unrelated VNC endpoints. Files never access the entire container home.

**Flameshot** opens a selection overlay for screenshots. Press Esc to cancel. **OBS Studio** is for screen video recording; choose a local destination or save into **RPA Exchange** to download the recording in the authenticated web UI. The web transfer has no product-imposed byte quota; available disk space and the existing authenticated session still apply.

**VSCodium** is the MIT-licensed editor, installed from an unmodified, SHA-256-pinned upstream Linux package. No third-party editor extensions are preinstalled.
