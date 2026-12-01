# RPA Sandbox 데스크톱: 첫 녹화 시작하기

AI 계정, MCP 서버, VS Code 없이도 데스크톱 녹화를 시작할 수 있어요.

![데스크톱 앱 Quick Start 화면](media/desktop-quick-start.png)

## 1. 녹화할 화면 준비하기

**RPA Sandbox → Home → Quick Start**를 엽니다. **Workspace**에서 녹화를 저장할 작업 공간을 확인하고 둘 중 하나를 고르세요.

- **Create an Ubuntu Sandbox:** 컴퓨터에서 Docker Desktop이나 Podman Desktop을 먼저 실행한 뒤 Quick Start에서 해당 엔진을 선택하고 **Set Up Sandbox**를 누릅니다. 최초 실행은 녹화 환경과 Ubuntu 데스크톱을 준비하므로 시간이 걸릴 수 있어요.
- **Connect an Existing Desktop:** 이미 사용하는 VM이나 데스크톱의 VNC 주소와 포트를 입력합니다. 필요한 경우에만 비밀번호를 입력하고 **Save and Test**를 누릅니다. 녹화 도구가 준비되지 않았다면 **Prepare Recording Tools**를 누르세요. 연결 점검은 VNC 응답만 확인하고, 인증은 실제로 화면을 열 때 확인합니다. 입력한 VNC 비밀번호는 현재 앱 세션에만 남고 작업 공간 설정에는 저장하지 않아요.

막히면 **Settings & Diagnostics → Diagnostics → Run Checks**에서 확인하세요. 저장된 화면 주소, 컨테이너 엔진, 녹화 환경을 각각 점검하며 설정을 바꾸거나 컨테이너를 시작하지 않습니다.

## 2. 간단한 동작 녹화하기

1. **Quick Start**에서 **Open Desktop**이나 **Record a Workflow**를 선택하고, 레코더에서 녹화를 시작합니다.
2. 샌드박스 안에서 빈 텍스트 편집기를 열고 `Hello from RPA Sandbox` 같은 짧은 문장을 입력합니다. 첫 녹화에는 개인 정보나 비밀번호를 사용하지 마세요.
3. 녹화를 중지하고 이름을 붙입니다. 웹 UI에서 저장된 녹화를 고르고 **Replay**를 누릅니다. 다시 실행하기 전에는 처음 녹화를 시작했던 화면으로 되돌려 두세요.

## 3. 녹화와 실행 기록 찾기

- **Workflows:** 컬렉션을 만들거나 선택하고 **Add Workflows…**로 녹화를 담습니다. **Remove from Collection**은 목록에서만 빼며, 원본 녹화는 남습니다. 아이콘을 지정하거나 ZIP으로 내보낼 수 있어요.
- **Run History:** **Manual**이나 **Agents**로 실행 기록을 찾습니다. 실행자 정보가 없는 기록은 **Unknown**으로 표시합니다.
- **Agent Connection:** AI 앱 연동을 원할 때만 사용합니다. **On this computer**와 **Connect by URL** 중 하나를 고릅니다. 로컬에서 URL 확인이 성공해도 외부 앱의 연결까지 성공한 것은 아니에요.

[데스크톱·멀티뷰 안내](guide.ko.md) · [English](quick-start-desktop.en.md)
