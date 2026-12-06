# Build a VNC sandbox on macOS with UTM or VirtualBox

[한국어](vm.ko.md) · [Guest auto-login and power settings](guest.en.md) · [Container desktop](container.en.md)

| Example | Desktop source | Mac-side VNC address |
| --- | --- | --- |
| UTM with QEMU, Debian or Windows | QEMU exposes the VM display, including boot | `127.0.0.1:5900` |
| VirtualBox, Debian Xfce or Windows | A guest VNC server shares the console desktop through NAT | `127.0.0.1:5902` |

### UTM on macOS

1. Install UTM. Choose **Create a New Virtual Machine → Virtualize**, then Linux or Windows. On Apple silicon use a Debian arm64 installer or Windows 11 Arm64 media. On Intel use x86-64 media. Choose the **QEMU** backend for this procedure. The VM editor should have a QEMU pane. Keep a display device and Shared Network enabled. [UTM Windows installation](https://docs.getutm.app/guides/windows/) · [UTM Linux guests](https://docs.getutm.app/guest-support/linux/)
2. Attach the installer ISO, allocate disk and memory suitable for the OS, boot, and complete installation. For Debian select a graphical desktop. For Windows follow UTM’s Windows wizard and install its guest tools. Eject the installer and confirm the installed desktop boots. Shut the guest down before editing its VM configuration.
3. In the VM editor open **QEMU → Arguments/Parameters → Custom Arguments**. Add `-vnc 127.0.0.1:0` as shown below. If the editor accepts one argument token per row, add `-vnc` and `127.0.0.1:0` separately. Check the generated command line for that option and value. Save and start the VM. [UTM QEMU settings](https://docs.getutm.app/settings-qemu/qemu/) · [QEMU display options](https://www.qemu.org/docs/master/system/invocation.html)
4. Display number 0 maps to TCP port 5900. If another VM owns that port, use `127.0.0.1:1` and connect to 5901. This example permits connections from local Mac processes without a VNC password. Keep the loopback binding.
5. In the guest configure [automatic login, screen blanking and sleep](guest.en.md). Set the desktop to **1920 × 1080 at 100%**, and use 100% browser zoom. Keep the Mac awake during the run.

![UTM QEMU custom argument showing -vnc 127.0.0.1:0](../media/sandbox/utm-qemu-vnc.png)

### VirtualBox on macOS

1. Install the VirtualBox build for your Mac processor. Create a VM, attach a supported guest installer of matching architecture, select **NAT** for Adapter 1, and install a graphical desktop. Debian Xfce below uses X11. For Windows check your VirtualBox release’s host/guest support matrix, particularly on Apple silicon. [VirtualBox user guide](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/)
2. With the VM off, open **Settings → Network → Adapter 1 → NAT → Port Forwarding**. Add a TCP rule with host IP `127.0.0.1`, host port `5902`, empty guest IP (NAT DHCP), and guest port `5900`. Boot the VM. The standard VirtualBox Remote Display option speaks RDP. This recipe uses a VNC server inside the guest. [Oracle NAT forwarding](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/networkingdetails.html)
3. **Debian Xfce** — In a terminal inside the graphical session, install `x11vnc`, create its password, then test screen sharing. Enter the following as the sandbox user. Use sudo only for installation.

   ```sh
   sudo apt update
   sudo apt install x11vnc
   mkdir -p -m 700 ~/.vnc
   x11vnc -storepasswd ~/.vnc/passwd
   x11vnc -display "$DISPLAY" -rfbport 5900 -rfbauth "$HOME/.vnc/passwd" -forever -shared
   ```

   In **Settings → Session and Startup → Application Autostart**, add the same last command with the actual display and an absolute password-file path, for example `x11vnc -display :0 -rfbport 5900 -rfbauth /home/rpa/.vnc/passwd -forever -shared`. Check `echo "$DISPLAY"` first. Close the foreground test with Ctrl+C before testing autostart on reboot. [Debian x11vnc manual](https://manpages.debian.org/trixie/x11vnc/x11vnc.1.en.html)
4. **Windows x64** — Install TightVNC Server inside the guest, select service installation and automatic startup, set the **primary/control** password, and allow the service on the guest NAT interface on TCP 5900. If Windows Firewall blocks it, allow the server for that interface/profile only. Keep the VM on NAT. [TightVNC Windows documentation](https://www.tightvnc.com/docs.php)
5. Apply the [guest settings](guest.en.md), reboot and connect to `127.0.0.1:5902`. If the Mac port opens but the desktop does not appear, check that the guest VNC service is listening and that the Debian desktop session has logged in.

![Debian demo running in VirtualBox](../media/juice-shop-demo.jpg)

### Confirm control from RPA Sandbox

On the Mac run `nc -w 3 127.0.0.1 5900` (5902 for VirtualBox). A VNC server sends a greeting beginning with `RFB`. Press Ctrl+C. In **RPA Sandbox → Setup & Diagnostics → Configure VNC Target**, set the host, TCP port and VNC password for your chosen route. Run **Check Environment and VNC**, open the viewer, and type `aA1!` in a guest text editor to check focus and keyboard layout. Set Recorder **Display Scale** to **1.0**. Open the application URL separately in the guest browser. See the [recorder guide](../guide.en.md).

![Earlier VS Code extension layout showing setup and VNC controls](../media/vscode/vscode-sidebar.png)

![VNC target and replay controls in the Recorder GUI](../media/recorder/recorder-gui.png)
