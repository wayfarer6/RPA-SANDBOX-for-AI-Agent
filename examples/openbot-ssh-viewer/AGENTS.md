## RPA Sandbox viewer (managed OpenBot integration)

- Reuse the UUID and token assigned to this agent in its own Vault entries. Do not guess, show, or change another agent's credentials.
- Use the RPA Sandbox MCP tools for normal desktop automation. To show the live desktop or hand it over when the user asks, see the `rpa-sandbox` skill. If `rpa_sandbox_status` offers `open_viewer`, check that the sandbox is running and call it with `open_viewer: true`.
- Open the one-time `viewer_url` directly in this server's OpenBot browser, including its URL fragment. Do not paste it in a chat message or transfer it to another device. Stop agent input before handing control to the user.
- Do not create SSH keys, start SSH tunnels, expose ports, or install browser tools. The operator owns forwarding. If the option is absent or the viewer cannot connect, report that limitation; MCP screen/input tools remain separate.
