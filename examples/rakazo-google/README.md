# Google homepage with Rakazo and RPA Sandbox

[한국어](README.ko.md) · [Rakazo integration guide](../../docs/integrations/rakazo-integration.en.md)

This demo opens the public Google homepage in a dedicated Linux VNC browser. The workflow uses keyboard input through RPA Sandbox, not Selenium, Playwright, or an HTTP fetch. It does not search, sign in, or dismiss prompts.

1. Open Firefox or Chromium in the test guest, with its address bar visible. The documented run used 1280 × 800 at 100% scaling and initialize English/Korean OCR before the first run.
2. Copy the recording folder `2026-11-30-16-30-00` into the MCP server's configured recordings folder. In Rakazo, assign RPA Sandbox to your demo bot.
3. Ask the bot to find, inspect, and run **Google | Open the public homepage** with RPA Sandbox MCP. A successful tool response includes exit code `0` and a confirmation that the Google address and search controls were read from the VNC screen.

Suggested prompt:

> Use RPA Sandbox MCP to inspect and run only the workflow “Google | Open the public homepage”. Report whether it verified the expected screen. Do not search or sign in. If a consent dialog, challenge, or error appears, stop and report it.

A manual check should confirm the same page in the VNC viewer. If a consent page prevents the search controls from appearing, the replay stops without clicking anything. The owner may review the visible prompt separately before retrying.

## Run with Robot Framework

With the same VNC settings configured in the environment, use the installed RPA Sandbox Python environment. If you copied the recording outside the repository, set `RPA_RECORDER_FILE` to the installed `server/gui_recorder-v7.py` first.

```sh
python -m robot --outputdir results/rakazo-google examples/rakazo-google
```


## What was verified

The screenshots are from an isolated Chromium desktop reached through VNC. The command mounted in Rakazo's API container initialized the MCP connection, listed the tools, inspected this recording and replayed it. The strict run returned `exit_code: 0` after checking the visible Google origin and search controls with OCR. This verifies the transport and replay, not account-level registration or a bot chat run.

![Chromium in the isolated VNC desktop before replay](../../docs/media/rakazo/01-browser-ready.png)
![Google home page visible in Chromium after its OCR checkpoint passed](../../docs/media/rakazo/02-google-verified.png)

The [input-only variant](2026-11-30-16-30-01) requires [v0.5.34 or newer](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/tag/v0.5.34) and the explicit `allow_unverified: true` argument. Add `include_image: true` only when the final screen can be shared. The run records `unverified` even if sending the input returns exit code 0.
