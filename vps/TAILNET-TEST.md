# Self-hosted Agent Sandbox: Home-server Tailscale verification

[한국어](TAILNET-TEST.ko.md) · [Full terminal transcript](TAILNET-TEST-TRANSCRIPT.txt)

![Serve, MCP verification rendered from captured terminal output](media/tailnet-serve-verification.png)

Host and account names are redacted. No token values were captured.

1. Installed using [Quick Start](README.md#quick-start), verified checksums and started the systemd user service. The gateway listened only on `127.0.0.1:8787` with a discovery-only default profile.
2. Checked existing routes; added `sudo tailscale serve --bg --https=8443 http://127.0.0.1:8787`, allowlisted the exact HTTPS origin and restarted the gateway. [Serve reference](https://tailscale.com/docs/reference/tailscale-cli/serve)
3. A second Tailnet device (a Mac) verified TLS and received HTTP 401 without credentials. An authenticated read-only MCP test initialized a session and listed seven tools. No workflow was executed.
4. A temporary custom-MCP registration in the Mac Codex app server also discovered seven tools without running any workflow. This was not a persistent registration in the current ChatGPT conversation.

From an authorized Tailnet client, substitute your actual hostname, port, and private token-file path:

```sh
tailscale serve status
curl -sS -o /dev/null -w 'HTTP %{http_code}; TLS %{ssl_verify_result}\n' \
  https://vps.example-tailnet.ts.net:8443/mcp/default
rpa-sandbox doctor https://vps.example-tailnet.ts.net:8443/mcp/default \
  "$HOME/rpa-sandbox/config/default-agent.token"
```

Rakazo's app registration, the stopped OpenBot instance, and noVNC handoff remain unverified. Public Funnel was not enabled; the [optional setup](README.md) is documented separately.
