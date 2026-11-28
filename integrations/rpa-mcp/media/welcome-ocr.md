# Verify or repair required OCR support

**Create Python Environment** installs and checks the platform’s OCR backend automatically. Use **Install OCR Packages** to repair an existing environment or change its backend. RPA Sandbox checks for a compatible NVIDIA GPU and driver and selects the CUDA build when available. It uses the CPU build if CUDA is unavailable or fails its runtime check. You can also select CPU explicitly.

OCR is required for recording and MCP. RPA Sandbox initializes and checks the runtime at startup. If it cannot start in VS Code, RPA Sandbox asks before setting up the environment. The first OCR checkpoint may download recognition models.

On macOS 13+, install Xcode Command Line Tools. The MCP server builds the native helper and automatically selects Apple Vision OCR. The installed macOS version determines available recognition languages.
