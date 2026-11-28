# Start an Ubuntu desktop for this workspace

1. Open the workspace folder that will own the sandbox. Create/select its Python environment in Setup.
2. Start your Docker or Podman engine. On Linux, use the current user's configured engine; the extension does not run sudo.
3. Select **Start Workspace Container** and choose **docker** or **podman**. The first run builds Ubuntu XFCE with Firefox; allow time for package downloads.
4. Wait for the 1920 × 1080 VNC desktop to become ready. The extension saves its VNC target for this workspace automatically.
5. Open **Web Console / Replay** to view the guest. Use **Workspace Container Status** to inspect the container, or **Stop Workspace Container** to stop it while keeping its home directory.

Configuration, build logs and the persistent guest home are stored under this workspace's `config/` and `sandbox/`. Docker Compose or a Podman Compose provider must already be available. This feature manages containers, not virtual machines.
