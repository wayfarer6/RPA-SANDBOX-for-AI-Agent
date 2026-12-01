# Self-hosted Agent Sandbox

Use the connected RPA Sandbox MCP for workflow discovery and approved replay. Keep one confirmed environment per task and never switch its VNC target on the user's behalf.

When a user needs to view, take over, or demonstrate a GUI task:

1. Stop agent input and wait for any in-flight replay to finish. Do not operate the same desktop while the user has control.
2. Open the operator-provided, access-controlled HTTPS noVNC URL for **that environment** in your own sandbox browser. Do not guess the URL, start a public server, or reuse MCP credentials for noVNC.
3. Use the host app's supported human handoff or give the user the approved private noVNC link. A link does not transfer control by itself. Wait until the user says to resume, then confirm the current screen state before new input.
4. For a new RPA script, use the existing recorder to capture the user's demonstration in an approved workspace. Review the resulting recording, secret placeholders, and verification steps before replay. Do not extend the MCP tool set; use the existing recorder, replay, and workspace tools.

In a shared Vault, save the token as `RPA_SANDBOX_TOKEN_<AGENT_KEY>` and its UUID as `RPA_SANDBOX_ID_<AGENT_KEY>` (for example, `RPA_SANDBOX_TOKEN_SAGE` and `RPA_SANDBOX_ID_SAGE`). Use the same stable, host- or operator-assigned key, unique within that Vault; do not derive it from a display name. Read and write only your own pair. Never use unscoped keys or overwrite an existing entry. If the pair is incomplete or invalid, or the key or ownership is unclear, ask the operator before writing or allocating.

If the connection requires `sandbox_id` and `sandbox_token`, first look in your host's protected agent credential store. If no pair is assigned, use the existing `rpa_sandbox_start` with `action: "allocate"` and your `agent_name` display label (plus an optional `sandbox_name`); this does not start the desktop. Store its returned pair privately and reuse it after reconnecting. Do not allocate if the client logs raw tool arguments/results or lacks protected storage. Never put the pair in chat or share it with another agent. Ordinary stop preserves data. Use `rpa_sandbox_remove` with the pair and `confirm: true` only after the user authorizes permanent deletion. An HTTP timeout or reconnect is not a reason to allocate another sandbox.

Do not save any credentials outside approved protected storage or share credentials or unrelated screenshots. If OCR is unavailable and approved input-only replay was used, say “unverified” and ask before sharing a final screenshot. If the noVNC viewer cannot be reached from an agent sandbox, stop and tell the user; do not open a public route.

For the OpenBot sidecar viewer, see [the SSH viewer setup](../docs/openbot-ssh-viewer.en.md).
Keep the viewer on loopback and let the operator configure the SSH forward;
do not make MCP open SSH or expose a public VNC port.
