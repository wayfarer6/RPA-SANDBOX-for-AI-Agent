# Set up Python

1. Open a project folder in VS Code.
2. Choose **Create Python Environment** to create or reuse `.venv` in that folder. This command installs and checks OCR if needed. For a multi-root workspace, select the folder for the environment.
3. To use an existing Python 3.10+ interpreter, choose **Select Python Interpreter**.

**Required display setup.** Set the VNC guest to Full HD (1920 × 1080) with 100% display scaling. Set **RPA Sandbox Display Scale** to **1.0** before recording or replaying.

The web recorder and the included MCP server use the selected Python. Continue with **Install required Python packages** before recording.

On macOS 13+, install Xcode Command Line Tools for the native Apple Vision OCR helper. On Apple Silicon, the helper runs as ARM64.
