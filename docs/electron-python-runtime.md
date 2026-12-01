# Electron desktop: bundle the Python engine

Electron can replace the Tkinter **desktop shell** without rewriting the Python recorder, replay engine, VNC proxy, collections, and MCP implementation. The desktop build stages a native CPython runtime as an application resource, so users do not have to install Python, pip, Tkinter or Node separately. This is a prototype for the next desktop app, not a change to the released Tkinter app or its settings.

## Resource contract

Use a relocatable, GIL-enabled [CPython 3.13 install-only distribution](https://github.com/astral-sh/python-build-standalone/blob/main/docs/distributions.rst#install-only-archive) matching the OS and architecture of the builder and the app. For a release, pin the exact distribution artifact and its SHA-256 before extracting it. The stager consumes an **explicit local, already extracted** Python directory. It does not download or select a runtime for you.

```sh
node desktop/electron/runtime-stage.cjs \
    --python-root /absolute/path/to/extracted/python \
    --resources /absolute/path/to/staging/Resources \
    --without-tk
```

For a functional recorder bundle, add a local wheelhouse and a lock file with one `name==version --hash=sha256:...` line per wheel, including transitives. Provide the platform-appropriate noVNC, websockify, Robot Framework and OCR wheels declared by the current requirements. The staged pip uses a local index-free, hash-checked installation into the copied runtime; it does not modify the builder's source runtime. For macOS, also add `--build-vision`. The native Swift helper builds on the packaging machine, not on a user's first launch.

The generated `runtime.json` reports the version, architecture, relative executable and recorder/MCP entry points, and package availability. Package `python/`, `rpa/`, `skills/`, and (when present) `vision-cache/` **outside** ASAR. Resolve them from [Electron's process.resourcesPath](https://www.electronjs.org/docs/latest/api/process#processresourcespath-readonly); spawn the absolute Python executable with an argv array, no shell or system-Python fallback. Use an app-owned data directory for recordings and logs, not the signed resources. Set `RPA_VISION_CACHE` to the packaged `vision-cache/` for the prebuilt macOS helper.

Use `rpa/record.py` or `rpa/server.py` for Electron workers. Do **not** call the current `desktop/welcome.py` or `gui_recorder-v7.py --gui`: those entry points instantiate Tk. `record.py --collections` is used as a headless staging smoke; a bare Python bundle does **not** provide recording, browser viewing, or OCR without the corresponding dependencies.

## Validation and release gates

- On macOS Apple Silicon, standalone CPython 3.13.18 was moved into a new resource directory, with Tk removed and the test environment's PATH/HOME pointed at a scratch directory. The bundled interpreter loaded the real collection/recorder command. With an offline wheelhouse and prebuilt Vision helper, the staged runtime recognized Korean and English text in a synthetic image without compiling at runtime. The complete local resource set was about 147 MB uncompressed, before Electron or platform installer compression.
- Run the local recorder integration smoke with the staged interpreter, from the repository root:
  ```sh
  "/absolute/staging/Resources/python/bin/python3" -I -B \
      desktop/electron/runtime-smoke.py "/absolute/staging/Resources"
  ```
  The smoke uses a local disposable RFB endpoint and real headless recorder/noVNC commands. For the tested arm64 stage, it loaded the protected noVNC page, recorded a key press and release, and exported the recording. It is not a clean-machine installation test and does not boot a VM or test Docker.
- Windows and Linux need their own runtime artifacts and wheel locks. Windows needs its CRT dependencies covered by the installer; Linux must target the supported glibc floor. Test clean target machines without Python/Tk, execute smoke tests on every advertised architecture, and verify each platform minimum OS, signing/notarization, and bundled CPython/wheel licenses and third-party notices before release.
- OCR remains separate from interpreter bundling. macOS uses native Vision and platform-appropriate image wheels. Windows/Linux need a matching PaddlePaddle build and models; one CPU/GPU build cannot cover every target. Verify actual OCR and failure-state behavior for each shipped variant. Docker, Podman or an existing VNC desktop remains a separate backend requirement.
