---
name: rpa-sandbox-vps
description: Use a self-hosted RPA Sandbox MCP and hand over its approved noVNC screen to a person.
---

# Self-hosted Agent Sandbox

Use the connected RPA Sandbox MCP for workflow discovery and approved replay. Keep one confirmed environment per task and never switch its VNC target on the user's behalf.

When a user needs to view, take over, or demonstrate a GUI task:

1. Stop agent input and wait for any in-flight replay to finish. Do not operate the same desktop while the user has control.
2. Open the operator-provided, access-controlled HTTPS noVNC URL for **that environment** in your own sandbox browser. Do not guess the URL, start a public server, or reuse MCP credentials for noVNC.
3. Use the host app's supported human handoff or give the user the approved private noVNC link. A link does not transfer control by itself. Wait until the user says to resume, then confirm the current screen state before new input.
4. For a new RPA script, use the existing recorder to capture the user's demonstration in an approved workspace. Review the resulting recording, secret placeholders, and verification steps before replay. Do not extend the MCP tool set; use the existing recorder, replay, and workspace tools.

If the connection requires `sandbox_id` and `sandbox_token`, obtain your own preallocated pair from the owner through the host's protected agent credential store. Do not use this profile if tool arguments or results are recorded without redaction. Reuse the same credentials after reconnecting; never put them in chat or share them with another agent. If the pair is missing or permanent deletion is needed, ask the owner to use the local sandbox controls. Stop preserves data; an HTTP timeout or reconnect is not a reason to allocate another sandbox.

Do not save any credentials outside approved protected storage or share credentials or unrelated screenshots. If OCR is unavailable and approved input-only replay was used, say “unverified” and ask before sharing a final screenshot. If the noVNC viewer cannot be reached from an agent sandbox, stop and tell the user; do not open a public route.
