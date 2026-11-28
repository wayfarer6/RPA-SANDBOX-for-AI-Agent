# Set up Python


On Windows, setup automatically finds **Python 3.13 (64-bit)** and uses only the workspace `.venv` interpreter. An incompatible existing `.venv` is backed up before replacement. [Download the Python installer (.exe)](https://www.python.org/ftp/python/3.13.16/python-3.13.16-amd64.exe) with pip and Tcl/Tk enabled. In VS Code, use **Setup → Create Python Environment**; a global interpreter cannot replace the workspace interpreter on Windows.
1. Open a project folder in VS Code.
2. Choose **Create Python Environment** to create or reuse `.venv` in that folder. This command installs and checks OCR if needed. For a multi-root workspace, select the folder for the environment.
3. To use an existing Python 3.10+ interpreter, choose **Select Python Interpreter**.

**Required display setup.** Set the VNC guest to Full HD (1920 × 1080) with 100% display scaling. Set **RPA Sandbox Display Scale** to **1.0** before recording or replaying.

The web recorder and the included MCP server use the selected Python. Continue with **Install required Python packages** before recording.

On macOS 13+, install Xcode Command Line Tools for the native Apple Vision OCR helper. On Apple Silicon, the helper runs as ARM64.


## macOS Recorder GUI

Install the Homebrew Tkinter add-on for the Python version selected in RPA Sandbox. For Homebrew Python 3.12, run:

```sh
brew install python-tk@3.12
"$(brew --prefix python@3.12)/bin/python3.12" -m tkinter
```

Replace `3.12` with your interpreter’s major and minor version. The second command should open a Tk test window. In VS Code, use **Select Python Interpreter** to choose that Homebrew Python. If you use a workspace `.venv`, verify that `.venv/bin/python -m tkinter` also opens the test window. Then choose **Open Recorder GUI**.

If your Python comes from another distributor, use its documented Tkinter setup. Tkinter is required for the desktop Recorder GUI. Web recording and headless MCP replay can run without it.
