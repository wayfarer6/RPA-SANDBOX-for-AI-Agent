# Run a Debian VNC desktop with Podman or Docker

[한국어](container.ko.md) · [VM desktops](vm.en.md) · [Recorder setup](../guide.en.md)

The [Containerfile](container/Containerfile) builds Debian 13 with Firefox ESR, xterm, Openbox and TigerVNC. Its [startup script](container/desktop.sh) opens a 1920 × 1080 X11 desktop as the `sandbox` user with screen blanking disabled. There is no graphical login prompt. Workflows that launch apps through GNOME Shell need an Openbox-compatible launch step or a GNOME VM.

### 1. Start the engine on your Mac

- **Podman** — Install Podman and run `podman machine list`. On a new installation use `podman machine init` once, then `podman machine start`. If the machine is already running, continue. Set `engine=podman` in the terminal. [Podman machine](https://docs.podman.io/en/latest/markdown/podman-machine-init.1.html)
- **Docker** — Start Docker Desktop and wait for its engine. Set `engine=docker` in the terminal. [Docker Desktop for Mac](https://docs.docker.com/desktop/setup/install/mac-install/)

### 2. Build and set the VNC password

Run these commands from the repository root, in the same terminal where you set `engine`. The named volume stores the VNC password file across container recreation. Enter a dedicated VNC password at the prompt. Decline the optional view-only password for this replay example.

```sh
"$engine" info >/dev/null
"$engine" build -t localhost/rpa-vnc:guide -f docs/sandbox/container/Containerfile docs/sandbox/container
"$engine" volume create rpa-vnc-auth
"$engine" run --rm -it -v rpa-vnc-auth:/home/sandbox/vnc \
  localhost/rpa-vnc:guide tigervncpasswd /home/sandbox/vnc/passwd
```

### 3. Launch the desktop and connect

```sh
"$engine" run -d --name rpa-vnc-desktop --shm-size=512m \
  -p 127.0.0.1:5903:5901 -v rpa-vnc-auth:/home/sandbox/vnc \
  localhost/rpa-vnc:guide
"$engine" port rpa-vnc-desktop
"$engine" logs --tail 15 rpa-vnc-desktop
nc -w 3 127.0.0.1 5903
```

Expect an `RFB` greeting. Press Ctrl+C. Configure RPA Sandbox **on the Mac** with host `127.0.0.1`, port **5903** and the password from step 2. The server inside the container uses **5901**. Classic VNC authentication uses the first eight password characters; keep the published port on loopback. If 5903 is occupied, change only the host port in the publish mapping and recorder. [Docker port publishing](https://docs.docker.com/engine/network/port-publishing/) · [Podman run](https://docs.podman.io/en/latest/markdown/podman-run.1.html)

![Openbox desktop in the running container with xterm and Firefox](../media/sandbox/container-desktop.png)

In xterm, run `whoami`, `xrandr --current` and `xset q`. Check the active resolution and a screensaver timeout of zero. A container has its own loopback address. To open an app served by the Mac, use a reachable host address from Firefox; Docker Desktop provides `host.docker.internal`, and Podman commonly provides `host.containers.internal`. Confirm reachability from inside the container.

![Actual Debian 13 container showing the sandbox user, 1920 × 1080 and timeout zero](../media/sandbox/container-check.png)

### 4. Stop and resume

```sh
"$engine" stop rpa-vnc-desktop
"$engine" start rpa-vnc-desktop
```

After a restart, reconnect to the same host port and check the new desktop. Files in the container home survive stop/start. Removing the container also removes its writable layer. The named volume above persists only the password directory. If the connection is refused, first check `"$engine" ps -a`, then the container logs and published port. An authentication error calls for checking the password and volume from step 2.

## Watch the setup and first Robot test

[Watch the walkthrough with Korean and English captions · 1:09](../media/sandbox/robot-vnc-setup.mp4)

Recorded on macOS against the Podman Debian desktop. 0:00 Python and Robot Framework · 0:16 image and VNC password · 0:29 port mapping · 0:42 Robot execution · 0:55 guest screen · 1:02 HTML report.

From the repository root, focus the English Firefox window in the guest and ensure the Apple Command Line Tools are available. The guide publishes 5903; the video uses 5904 for a separate instance. The password prompt does not echo input.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export RPA_VNC_HOST=127.0.0.1 RPA_VNC_PORT=5903
printf 'VNC password: '
read -rs VNC_PASSWORD
printf '\n'
export VNC_PASSWORD
robot -d results/vnc docs/sandbox/robot-demo/smoke.robot
unset VNC_PASSWORD
open results/vnc/report.html
```
