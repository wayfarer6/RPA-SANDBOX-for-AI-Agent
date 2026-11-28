# Connect an existing VNC target

1. Start the VNC server on the machine or VM you want to automate.
2. Choose **Configure VNC Target** and enter its hostname and port. The default is `127.0.0.1:5900`.
3. Enter the VNC password. If the server has no password, leave the field blank and press Enter. New noVNC sessions use this setting automatically.
4. Choose **Check Environment and VNC** to check the Python interpreter, OCR readiness, and VNC reachability.

**Required display setup.** In the VNC guest, set the resolution to **1920 × 1080 (Full HD)** and display scaling to **100%**. In RPA Sandbox, set **Display Scale** to **1.0**. Check these settings before recording or replaying.

The recorder’s local x11vnc auto-start setting is off by default.
