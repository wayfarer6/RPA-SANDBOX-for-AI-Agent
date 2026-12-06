# RPA Sandbox 데스크톱: 첫 녹화 시작하기

> **Windows x64 / Linux x86_64 (Electron):** [데스크톱 0.1.19 설치본](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/tag/desktop-v0.1.19)을 받으세요. Python이나 Tkinter를 따로 설치할 필요는 없어요. macOS는 아래의 기존 데스크톱 안내를 따르세요.

### Electron에서 첫 녹화

1. Windows는 MSI를 설치하고 시작 메뉴에서 **RPA Sandbox Desktop**을 엽니다. Linux는 AppImage에 실행 권한을 부여한 뒤 실행합니다. Linux에서 기본 보안 정책이 실행을 막으면 사용자 네임스페이스를 허용하는 앱 전용 설정이 필요합니다. Chromium 샌드박스를 끄지 마세요.
2. **Sandboxes**에서 실행 중인 Docker·Podman을 선택하고 **Start Sandbox… → Open Managed Desktop**을 사용하거나, **Add Desktop…**에서 기존 VNC 주소를 저장하고 **Check Connection → Open Desktop…**을 누릅니다.
3. **Record Managed Desktop** 또는 **Record Desktop…**을 선택한 뒤 **Start Recording → Stop & Review → Save Workflow**를 사용합니다. 나중에 같은 데스크톱에서 저장한 워크플로를 골라 재생하세요.
4. 이전 설치에서 만든 녹화를 쓰려면 **Settings & Diagnostics → Open Recordings Folder…**에서 기존 녹화 폴더를 선택하세요. Windows에서는 구형 앱과 나란히 설치되며, 녹화가 열리는 걸 확인하기 전에는 구형 앱을 지울 필요가 없어요.

**로컬 HTTP MCP:** **MCP Connection**에서 로컬 HTTP 리스너를 시작하고 Tailscale 주소는 비워 두세요. MCP 요청을 보내는 앱도 RPA Sandbox와 같은 컴퓨터에서 실행되어야 합니다. [같은 Mac의 OpenBot 연결 예시](integrations/openbot/openbot-local.ko.md)처럼 표시된 `http://127.0.0.1:8787/mcp/default`(또는 선택한 포트)를 넣고 복사한 `Bearer …` 값을 Authorization 칸에 붙여 넣으세요. 클라우드나 다른 컴퓨터에서 실행되는 에이전트는 이 주소에 연결할 수 없습니다. 다른 기기에서 접속할 때는 Tailscale Serve 같은 별도 HTTPS 연결을 설정하세요.

Windows에서는 선택한 녹화 폴더를 조회할 수 있습니다. 재생·화면 도구는 직접 허용한 뒤 저장한 VNC 데스크톱이나 실행 중인 관리형 샌드박스를 고르세요. Windows HTTP에서는 에이전트별 샌드박스를 새로 만들 수 없습니다. OCR 체크포인트에는 별도 OCR 환경이 필요합니다. 같은 Windows 버전의 이전 설치본에서 교체할 때는 녹화 폴더를 보존한 채 앱만 제거하고 새 MSI를 설치하세요.

### macOS 및 이전 데스크톱

AI 계정, MCP 서버, VS Code 없이도 데스크톱 녹화를 시작할 수 있어요.

![데스크톱 앱 Quick Start 화면](media/desktop/desktop-quick-start.png)

## 1. 녹화할 화면 준비하기

**RPA Sandbox → Home → Quick Start**를 엽니다. **Workspace**에서 녹화를 저장할 작업 공간을 확인하고 둘 중 하나를 고르세요.

- **Create an Ubuntu Sandbox:** 컴퓨터에서 Docker Desktop이나 Podman Desktop을 먼저 실행한 뒤 Quick Start에서 해당 엔진을 선택하고 **Set Up Sandbox**를 누릅니다. 최초 실행은 녹화 환경과 Ubuntu 데스크톱을 준비하므로 시간이 걸릴 수 있어요.
- **Connect an Existing Desktop:** 이미 사용하는 VM이나 데스크톱의 VNC 주소와 포트를 입력합니다. 필요한 경우에만 비밀번호를 입력하고 **Save and Test**를 누릅니다. 녹화 도구가 준비되지 않았다면 **Prepare Recording Tools**를 누르세요. 연결 점검은 VNC 응답만 확인하고, 인증은 실제로 화면을 열 때 확인합니다. 입력한 VNC 비밀번호는 현재 앱 세션에만 남고 작업 공간 설정에는 저장하지 않아요.

막히면 **Settings & Diagnostics → Diagnostics → Run Checks**에서 확인하세요. 저장된 화면 주소, 컨테이너 엔진, 녹화 환경을 각각 점검하며 설정을 바꾸거나 컨테이너를 시작하지 않습니다.

## 2. 간단한 동작 녹화하기

1. **Quick Start → Open Desktop**에서 게스트의 빈 문서를 준비합니다. 게스트를 1920×1080, 배율 100%로 맞추고 레코더의 Scale은 1.0으로 둡니다.
2. **Record a Workflow → Start Recording**을 누르고 noVNC 게스트에 `Hello from RPA Sandbox`를 입력합니다. 개인 정보나 비밀번호는 쓰지 않습니다. 브라우저 사이드바의 **Stop Rec** 또는 레코더의 **Stop Recording**으로 녹화를 저장합니다.
3. 같은 편집기의 빈 문서로 돌아갑니다. noVNC 사이드바의 **Saved workflow**에서 녹화를 고른 뒤 **Run Workflow**를 누르세요. 문장이 한 번만 나타나는지 확인합니다.

## 3. 녹화와 실행 기록 찾기

- **Workflows:** 컬렉션을 만들거나 선택하고 **Add Workflows…**로 녹화를 담습니다. **Remove from Collection**은 목록에서만 빼며, 원본 녹화는 남습니다. 아이콘을 지정하거나 ZIP으로 내보낼 수 있어요.
- **Run History:** **Manual**이나 **Agents**로 실행 기록을 찾습니다. 실행자 정보가 없는 기록은 **Unknown**으로 표시합니다.
- **Agent Connection:** AI 앱 연동을 원할 때만 사용합니다. **On this computer**와 **Connect by URL** 중 하나를 고릅니다. 로컬에서 URL 확인이 성공해도 외부 앱의 연결까지 성공한 것은 아니에요.

[데스크톱 앱 가이드](desktop-app.ko.md) · [멀티뷰](guide.ko.md#여러-가상-데스크톱을-22로-보기) · [English](quick-start-desktop.en.md)
