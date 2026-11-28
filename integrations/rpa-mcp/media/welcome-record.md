# Record a workflow

> **Before you record:** Set the VNC guest to **1920 × 1080 (Full HD)** and **100% display scaling**, and set the recorder’s **Display Scale** to **1.0**. Use the same settings when replaying the workflow.

1. Confirm that the Python environment, OCR backend, recordings folder, and VNC target are ready.
2. Choose **Create Recording** and enter the title, description, target app, tags, and preconditions.
3. Choose **Start Recording**. The noVNC browser toolbar opens automatically. The viewer tries the saved VNC password when the server requires it.
4. Use the toolbar to mask credential input before typing, mark virtual-keyboard regions, or save OCR checks. When finished, choose **Stop and Save** in the VS Code recording editor.

The recordings folder receives a replay script, Robot wrapper, event log, and metadata.

Choose **Open Recorder GUI** to open the desktop recorder with the current Python, recordings folder, and VNC settings. The desktop window requires Tkinter and a graphical display on the extension host.
