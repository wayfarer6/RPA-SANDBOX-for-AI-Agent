# Open the RPA Sandbox in OpenBot's embedded browser

Use a single SSH tunnel to connect OpenBot to an RPA Sandbox viewer in another
environment. Keep the existing MCP STDIO connection. Do not publish VNC or noVNC ports.

1. Set `RPA_VIEWER_PORT=6080` for the MCP service using the Linux Docker socket
   Compose override, then recreate the service. The viewer binds only to
   `127.0.0.1:6080` on the RPA host. The page and WebSocket use the same port.
   Pick another unused port if necessary and use it on both ends.
2. Run the tunnel in the same network namespace as the OpenBot embedded browser.
   For containerized OpenBot, do not run it on the laptop or a different container's
   loopback.

   ```sh
   ssh -NT -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 \
     -L 127.0.0.1:6080:127.0.0.1:6080 rpa-viewer@rpa-host
   ```

   Verify the SSH host key, restrict the dedicated forwarding key to destination
   `127.0.0.1:6080`, and disallow interactive shells. Do not give the key to the agent.
3. On a running sandbox, call `rpa_sandbox_status` with the sandbox's own UUID and
   token and set `open_viewer: true`. Open the returned link directly in **OpenBot's
   embedded browser**, not in chat or the phone browser. The one-use link expires
   after 60 seconds. The viewer session lasts up to 15 minutes and allows keyboard
   and mouse input. Stop agent input while a person has control.

Leave the environment variable unset to disable the viewer. Normal MCP input
tools do not need a viewer. The local desktop app and VS Code keep their existing
viewer controls.

## Optional: enable RPA Exchange

With the same Linux Docker socket Compose override, the viewer’s file panel is
off unless the operator explicitly sets `RPA_VIEWER_FILES=1` and recreates the
service. This does not enable the viewer by itself: keep `RPA_VIEWER_PORT` and the
SSH tunnel configured as above. The session may view or transfer files only in
the selected guest’s **Home → RPA Exchange**. Use **Files → Upload** to send a file,
or **Refresh** and its download button to retrieve one. Existing names are not
overwritten. Unset `RPA_VIEWER_FILES` and recreate the service to turn files off.

For Streamable HTTP MCP deployment rather than this same-host STDIO relay,
see the separate [VPS guide](../vps/README.md). Neither option requires making
a VNC port public.
