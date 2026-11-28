# Use recorded workflows from an AI agent

RPA Sandbox includes an MCP server that lets an AI agent list, inspect, and run workflows you have recorded. The agent can use a desktop application through a known workflow even when the application offers no API or agent connector.

Record the routine once. The MCP server replays the saved clicks and keystrokes over VNC, so the agent does not need to inspect the screen and decide what to click at every step. This reduces repetitive computer-use agent (CUA) calls and leaves the agent free to decide when the workflow should run and what to do with its result.

For a workflow with an OCR checkpoint, replay checks the expected text and retries if needed. If the check still fails, the server returns a handover with the target, failed region, and retry details. An agent with computer-use access can inspect the live screen and decide how to continue from that point.

For example, record how to open a daily report in a legacy desktop app. An agent can run that routine as part of a larger reporting task and inspect the screen only if a prompt or unexpected layout blocks the workflow.

Open **MCP: List Servers** and start **rpa-sandbox**. The VSIX starts and checks OCR before publishing its tools. If the OCR backend is missing, VS Code asks before installing it. For compatible clients outside VS Code, use the MCPB bundle with a Python environment that already has the platform’s OCR dependencies.

The bundle also includes the **rpa-sandbox** skill, which describes how to find and replay a recording and handle OCR handover. In VS Code Copilot Chat with extension skill support, use `/rpa-sandbox`. In any client exposing the server’s tools, call `rpa_workflow_guide` to read the same instructions.
