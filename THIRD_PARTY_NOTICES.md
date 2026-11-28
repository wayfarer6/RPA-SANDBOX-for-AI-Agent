# Third-party notices

RPA Sandbox packages contain the project recorder, extension, MCP server, and their assets. The runtime dependencies below are installed separately and retain their upstream licenses. Consult the notices shipped with the installed distribution for its transitive dependencies, assets, models, and platform-specific binaries.

| Component | Use | Upstream licensing |
|---|---|---|
| noVNC | Browser VNC viewer, installed via the `novnc` Python distribution | MPL-2.0 for the core, with separate license terms for other files. [Upstream notice](https://github.com/novnc/noVNC/blob/master/LICENSE.txt) · [Python distribution](https://pypi.org/project/novnc/) |
| websockify | WebSocket-to-VNC proxy | LGPL-3.0. [Upstream COPYING](https://github.com/novnc/websockify/blob/master/COPYING) |
| PaddleOCR | OCR text detection and recognition | Apache-2.0. [Upstream license](https://github.com/PaddlePaddle/PaddleOCR/blob/main/LICENSE) |
| PaddlePaddle | CPU or GPU OCR runtime | Apache-2.0 for the upstream framework. GPU runtime components carry their own terms. [Upstream project](https://github.com/PaddlePaddle/Paddle) |
| RapidOCR | Optional OCR backend on Apple Silicon | Apache-2.0. [Upstream license](https://github.com/RapidAI/RapidOCR/blob/main/LICENSE) · [Model notices](https://github.com/RapidAI/RapidOCR/blob/main/python/MODEL_LICENSES.md) |
| Robot Framework | Staged replay | Apache-2.0. [Upstream license](https://github.com/robotframework/robotframework/blob/master/LICENSE.txt) |
| OWASP Juice Shop | Application targeted by the example recordings, installed separately | MIT. [OWASP project licensing](https://owasp.github.io/www-project-juice-shop/#licensing) |

This notice documents third-party components. A license for the RPA Sandbox source itself has not been specified in this repository.
