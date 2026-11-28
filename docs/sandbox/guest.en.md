# Keep a Debian or Windows sandbox ready for unattended VNC

[한국어](guest.ko.md) · [VM creation](vm.en.md)

Use a dedicated lab account. Automatic login gives anyone with VM console access its desktop. Configure both **boot** (automatic login) and **idle time** (display, lock and sleep). These steps run **inside the guest**.

## Debian with GNOME and GDM

1. Open **Settings → System → Users** (older GNOME versions have **Users** directly under Settings). Unlock the panel, select the sandbox user and enable **Automatic Login**. [GNOME automatic login](https://help.gnome.org/system-admin-guide/login-automatic.html)
2. In **Power**, set **Screen Blank** to **Never** and turn off **Automatic Suspend** for the available power modes. Under **Privacy & Security → Screen Lock**, turn off automatic screen locking. Alternatively, run these commands in a graphical terminal as the sandbox user. Running them as root writes settings for the wrong account.

   ```sh
   gsettings set org.gnome.desktop.session idle-delay 0
   gsettings set org.gnome.desktop.screensaver lock-enabled false
   gsettings set org.gnome.settings-daemon.plugins.power sleep-inactive-ac-type 'nothing'
   gsettings set org.gnome.settings-daemon.plugins.power sleep-inactive-battery-type 'nothing'
   ```

3. Check `gsettings get org.gnome.desktop.session idle-delay` and `gsettings get org.gnome.desktop.screensaver lock-enabled`. Expect zero and false. Site-wide managed policies may override local settings. [GNOME power policies](https://help.gnome.org/system-admin-guide/logout-automatic.html)

## Debian with Xfce and LightDM

1. Confirm `cat /etc/X11/default-display-manager` ends in `lightdm`. Create `/etc/lightdm/lightdm.conf.d/` if needed and use sudo to edit `50-rpa-autologin.conf` there. Replace `rpa` with the existing local user.

   ```ini
   [Seat:*]
   autologin-user=rpa
   autologin-user-timeout=0
   ```

2. Open **Settings → Power Manager**. Under **System**, set the inactivity/sleep timer to **Never**. Under **Display**, set **Blank after**, **Put to sleep after**, and **Switch off after** to **Never** for each available power source. In **Screensaver** disable activation on idle and the lock screen. If the image uses Light Locker, disable its automatic locking in its settings. [Xfce Power Manager](https://docs.xfce.org/xfce/xfce4-power-manager/preferences)
3. Reboot and confirm the Xfce session and the VNC autostart entry both load. If changing back, remove the two autologin settings and restore your previous power and lock settings.

These upstream Xfce screenshots show where to find the system inactivity and display timers. Set each applicable control to **Never** for the sandbox. [Xfce Docs](https://docs.xfce.org/xfce/xfce4-power-manager/preferences)

![Xfce System tab with inactivity settings](https://docs.xfce.org/_media/xfce/xfce4-power-manager/xfce4-power-manager-system-tab.png)

![Xfce Display tab with blank, sleep and off timers](https://docs.xfce.org/_media/xfce/xfce4-power-manager/xfce4-power-manager-display-tab.png)

## Windows 11

1. In the guest, run Microsoft Sysinternals **Autologon** as administrator. Choose the sandbox user, enter the computer name as the domain for a local account, enter its password, and choose **Enable**. Use the graphical dialog to keep the password out of shell history. Local administrators can recover the stored credential. Use **Disable** in the same tool to revert. [Microsoft Autologon](https://learn.microsoft.com/en-us/sysinternals/downloads/autologon)
2. Open **Settings → System → Power & battery → Screen, sleep & hibernate timeouts** (labels vary by release). Set display-off and sleep to **Never** while plugged in. In an elevated terminal, the equivalent timeouts for the active power plan are:

   ```powershell
   powercfg /change monitor-timeout-ac 0
   powercfg /change standby-timeout-ac 0
   powercfg /change hibernate-timeout-ac 0
   powercfg /query
   ```

   If the VM reports a battery, repeat the relevant commands with `-dc` in place of `-ac`. Zero means never. Record prior values in minutes if you want to restore them later. [Microsoft powercfg](https://learn.microsoft.com/en-us/windows-hardware/design/device-experiences/powercfg-command-line-options)
3. Search Settings for **Change screen saver**. Choose **None** and clear **On resume, display logon screen** if available. If the guest still locks, check **Accounts → Sign-in options → Dynamic lock** and any organization-enforced inactivity timeout. Ask the policy owner about a lab exception for managed machines.

## Verify across a restart and an idle period

Reboot the guest. Connect over VNC and confirm the intended desktop appears without entering the OS password. Leave the guest untouched longer than the previous display or sleep timeout, then reconnect. Confirm the same desktop is visible and accepts keyboard input. A boot-time disk encryption prompt happens before desktop autologin. If the whole VM pauses, check macOS host sleep and lid state. On AC power, `caffeinate -i` in a Mac terminal holds an idle-sleep assertion for the test until Ctrl+C.
