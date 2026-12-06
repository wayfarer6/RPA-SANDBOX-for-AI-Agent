# Windows host: two VirtualBox desktops for RPA Sandbox

[한국어](windows-virtualbox-vnc.ko.md) · [Banking demo](../examples/banking-agents.en.md)

Use two independent Windows guests when two agents need different browser sessions. This setup gives the host two VNC endpoints: `127.0.0.1:5901` for RPA Bank and `127.0.0.1:5900` for Gildong Bank. The banking demo itself uses fictional balances and transactions.

## Windows licensing

**A Windows VM needs its own valid Windows license or an entitlement that explicitly covers that virtual instance.** Installing free VirtualBox or free VNC software does not provide a Windows guest license. A Windows license already used by the physical host does not automatically license an additional guest. For two Windows guests, ensure both instances are covered. Some commercial subscriptions include virtualization rights; check the terms of the actual license rather than assuming every VM requires a new retail purchase. See [Microsoft's Windows virtualization licensing guidance](https://www.microsoft.com/licensing/guidance/Windows-11-Licensing-for-Virtual-Desktops).

## Prepare the guests

1. Install VirtualBox on the Windows host and create two VMs, for example `RPA-Bank` and `Gildong-Bank`. Install a licensed Windows guest in each.
2. Install Guest Additions. Inside each guest, set the display to **1920 × 1080**, Windows scaling to **100%**, and the browser zoom to **100%**. Use the English UI for this demo.
3. Give both guests NAT networking. Run the banks on the host from the repository root:

   ```powershell
   py -3 examples/gildong-bank/start_banks.py
   ```

4. In the guest browsers, open `http://10.0.2.2:8765/?lang=en` and `http://10.0.2.2:8766/?lang=en`. The rates page is `/financial_rates.html?lang=en` on either port. `10.0.2.2` is the host address under VirtualBox's default NAT configuration; custom networks can differ. [VirtualBox networking manual](https://download.virtualbox.org/virtualbox/7.2.10/UserManual.pdf)

Keep the two address roles separate: the recorder connects to a **host VNC port**, while the guest browser connects to a **host HTTP port**. `localhost` in a guest refers to that guest. `0.0.0.0` is the banks' listening address, not a browser destination.

## Option A: the open-source VirtualBox VNC extension

Oracle documents a separate, open-source **VNC** extension. It is experimental, unsupported, and described as initially available in the source distribution; do not assume an official ready-made Windows package exists for your VirtualBox release. It is different from the Oracle VirtualBox Extension Pack's RDP backend. Only one VRDE backend is active, and the VNC extension supports the US keyboard layout. [Oracle: Other Extension Packs](https://docs.oracle.com/en/virtualization/virtualbox/7.0/user/AdvancedTopics.html#other-extension-packs)

If you have a trusted VNC extension build matching your host architecture and installed VirtualBox version, power off the guests and use PowerShell:

```powershell
$VBox = "$env:ProgramFiles\Oracle\VirtualBox\VBoxManage.exe"
& $VBox extpack install 'C:\path\to\matching-vnc-build.vbox-extpack'
& $VBox list extpacks
# Continue only if the installed pack is named VNC and reports Usable: true.
& $VBox setproperty vrdeextpack VNC
& $VBox modifyvm 'RPA-Bank' --vrde on --vrde-address 127.0.0.1 --vrde-port 5901
& $VBox modifyvm 'Gildong-Bank' --vrde on --vrde-address 127.0.0.1 --vrde-port 5900
```

Set a distinct VNC password for each VM using `VBoxManage modifyvm <VM> --vrde-property VNCPassword=<value>`. Oracle notes this value is stored in the VM configuration; do not commit that configuration or use a real account password. Supply it separately to RPA Sandbox's VNC target configuration. The commands above use modern hyphenated option names; consult `VBoxManage modifyvm --help` if using an older version. [VBoxManage reference](https://docs.oracle.com/en/virtualization/virtualbox/7.1/user/vboxmanage.html)

If a compatible VNC extension is unavailable, use Option B. Installing the Oracle RDP extension alone does not make its endpoint speak VNC.

## Option B: a free VNC server inside each Windows guest

Install a Windows VNC server inside each guest, such as the GPL-licensed TightVNC 2 release. TightVNC's licensing differs between major versions; select the version and license that suit your setup. [Official downloads](https://www.tightvnc.com/download.php) · [Official licensing](https://www.tightvnc.com/licensing.php)

Configure each guest server to accept VNC on TCP 5900, require a VNC password, and allow simultaneous shared viewers. Allow the server through the guest firewall on the lab network. Power off the VMs before creating NAT forwards on the host:

```powershell
$VBox = "$env:ProgramFiles\Oracle\VirtualBox\VBoxManage.exe"
& $VBox modifyvm 'RPA-Bank' --natpf1 'rpa-vnc,tcp,127.0.0.1,5901,,5900'
& $VBox modifyvm 'Gildong-Bank' --natpf1 'gildong-vnc,tcp,127.0.0.1,5900,,5900'
```

These rules assume NAT on adapter 1. Do not enable Option A on the same host ports. Start both guests, sign into their desktops, and verify the VNC services are running. Binding the host forwards to loopback keeps the endpoints local to the recorder host. For a recorder on another machine, use an appropriately secured tunnel or a deliberate network configuration.

## Connect RPA Sandbox and Multi-View

1. Add two workspace folders to the VS Code window. Configure one for `127.0.0.1:5901`, the other for `127.0.0.1:5900` in **RPA Sandbox → Setup & Diagnostics → Configure VNC Target**. Keep each connection's password separate.
2. Run **Check Environment and VNC** in both workspaces. Install the recorder's OCR dependencies in each selected Python environment. Set recorder Display Scale to **1.0**.
3. In **Sandboxes**, click **Choose Desktops for Multi-View**. Confirm both desktops report **Connected**. Grid previews are view-only; focus a tile to interact with that desktop.
4. Open the appropriate bank in each guest. Use full-screen browser windows with the same layout for capture and replay. Save each bank's stages in its own recordings folder.
5. Keep dispatch serialized when using the shared MCP worker. A separate viewer can watch while recording; retry screen reads or replay once an active recording ends if the worker requests it.

A connected preview is not proof that a transaction succeeded. Verify the receipt, balance, and transaction history after a submission. For shuffled security keypads, read the current screen or pause for input; old recorded digit coordinates are not reusable.

If a VNC connection accepts authentication and then closes, check whether another viewer has requested exclusive access. Use shared connections for both Multi-View and the recorder. The actual banking video was captured from the available Windows guests on KVM/QEMU; the VirtualBox procedure here is a separate setup guide, not a claim that those guests were recorded on VirtualBox.
