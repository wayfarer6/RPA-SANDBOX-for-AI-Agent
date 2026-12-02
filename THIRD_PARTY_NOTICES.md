# Third-party notices

RPA Sandbox packages contain the project recorder, extension, MCP server, and their assets. The runtime dependencies below are installed separately and retain their upstream licenses. Consult the notices shipped with the installed distribution for its transitive dependencies, assets, models, and platform-specific binaries.

| Component | Use | Upstream licensing |
|---|---|---|
| noVNC | Browser VNC viewer, installed via the `novnc` Python distribution | MPL-2.0 for the core, with separate license terms for other files. [Upstream notice](https://github.com/novnc/noVNC/blob/master/LICENSE.txt) · [Python distribution](https://pypi.org/project/novnc/) |
| x11vnc | Optional external VNC server for a local X11 session | GPL-2.0. [Upstream project and notices](https://github.com/LibVNC/x11vnc) |
| websockify | WebSocket-to-VNC proxy | LGPL-3.0. [Upstream COPYING](https://github.com/novnc/websockify/blob/master/COPYING) |
| PaddleOCR | OCR text detection and recognition | Apache-2.0. [Upstream license](https://github.com/PaddlePaddle/PaddleOCR/blob/main/LICENSE) |
| PaddlePaddle | CPU or GPU OCR runtime | Apache-2.0 for the upstream framework. GPU runtime components carry their own terms. [Upstream project](https://github.com/PaddlePaddle/Paddle) |
| Apple Vision | Built-in OCR framework used on macOS | Supplied by macOS under Apple’s applicable terms. The project distributes its own Swift helper source. |
| Robot Framework | Staged replay | Apache-2.0. [Upstream license](https://github.com/robotframework/robotframework/blob/master/LICENSE.txt) |
| OWASP Juice Shop | Application targeted by the example recordings, installed separately | MIT. [OWASP project licensing](https://owasp.github.io/www-project-juice-shop/#licensing) |

RPA Sandbox's original code is licensed under the MIT License in `LICENSE`. The noVNC and
x11vnc distributions, the OCR engines, and downloaded OCR model artifacts remain under their
respective upstream licenses. Model terms and attribution can vary with the selected backend
and model. Consult the notices accompanying the exact files you install or redistribute.

## Sandbox workstation image

- **Misty Mountains** photograph by James Bloedel, [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Misty_Mountains_(Unsplash_zR40wedS1aQ).jpg), [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The workstation uses a cropped, tinted version with the RPA Sandbox logo and name.
- NanumGothicCoding is copied as font data from Ubuntu 24.04's `fonts-nanum-coding` package because Resolute does not publish it. The package copyright notice remains alongside the copied font data. No 24.04 libraries are used.
- Ubuntu packages and the Chromium package retain their component-specific notices under `/usr/share/doc` in the image. Native Chromium is from the signed [XtraDeb community PPA](https://launchpad.net/~xtradeb/+archive/ubuntu/apps); that PPA is not an Ubuntu system archive. Its APT preference only allows the Chromium-related packages used by this image.
- [KeePassXC-Browser](https://github.com/keepassxreboot/keepassxc-browser) is installed by Chromium policy from its upstream Chrome Web Store listing on first use. The image does not bundle a user database, password, passkey, or trusted browser connection.

### Ubuntu workstation desktop tools

- [VSCodium 1.143.17232](https://github.com/VSCodium/vscodium/releases/tag/1.143.17232), MIT. The image installs the unmodified upstream Linux package and retains its copyright, license, and bundled third-party notices. [Source and build recipes](https://github.com/VSCodium/vscodium/tree/1.143.17232). No proprietary editor extensions are included.
- [OBS Studio Ubuntu source packaging](https://launchpad.net/ubuntu/+source/obs-studio) and [Flameshot Ubuntu source packaging](https://launchpad.net/ubuntu/+source/flameshot): unmodified distribution packages. The installed version and source package are recorded in the image's dpkg database; original distribution copyright files are retained under `/usr/share/doc`.
