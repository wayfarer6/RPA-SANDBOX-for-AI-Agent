# Electron Workflows prototype

This experiment is separate from the shipping Tk desktop app. It applies the same card and details design across Home, Sandboxes, Workflows, Run History, Agent Connection and Settings & Diagnostics. The library design works with 56 px folder/collection icons, search, folder organization,
collection CRUD, custom icons and workflow membership. It uses the existing
recording database and never executes recordings when browsing or editing.
The initial example collections are synthetic and may be empty.

## Build and smoke test locally

1. Stage the bundled runtime and RPA backend as described in
   [Embedded Python](../../docs/electron-python-runtime.md).
2. In this directory, run `npm ci` and `npm exec -- install-electron` to fetch
   the pinned Electron binary.
3. Set `RPA_ELECTRON_RESOURCES` to the absolute directory produced by the
   runtime stager and run `npm start`. Use **Open Recordings Folder…** to opt in
   to an existing recording library; use a copy when testing edits.
4. Use `npm test` for the Python-backed storage test.
   To exercise the actual Electron renderer, choose a disposable profile:
   `RPA_ELECTRON_TEST_PROFILE="$(mktemp -d)" npm start -- --collection-smoke`.

### Local macOS app bundle

With a staged runtime, run `node package-mac-prototype.cjs /absolute/output-dir`.
The app copies Electron and its Python runtime into the same bundle and uses
an absolute interpreter path. It is an ad-hoc-signed prototype, not a notarized
installer or a production release. Windows and Linux still need their own
bundled runtime and installer tests. The Electron front end supports a saved existing VNC target and uses the Tk-free recorder to open a restricted local viewer. It reads real history from the current library and can copy an opt-in private local MCP configuration on macOS/Linux, but a copied configuration is not a connected client. It does not yet implement Docker/Podman guest management, Multi-View, Quick Start, remote MCP setup, archive controls or cross-platform installer verification.

The renderer is sandboxed and has no Node access. It can request only named
collection actions through a narrowly scoped preload bridge and bundle-local
UI; it does not browse remote content. See [Electron Security](https://www.electronjs.org/docs/latest/tutorial/security).
