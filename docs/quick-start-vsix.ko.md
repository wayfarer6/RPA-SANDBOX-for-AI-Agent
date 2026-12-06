# 빠른 시작: VS Code에서 RPA Sandbox 사용하기

테스트 데스크톱의 빈 편집기에 한 줄을 쓰는 동작을 녹화하고 재생해 봅니다. AI 계정, MCP 서버, 웹사이트, 앱 비밀번호는 필요 없어요.

[English](quick-start-vsix.en.md) · [전체 그림 가이드](guide.ko.md)

## 1. 확장을 설치하고 작업 폴더 준비하기

1. [VS Code Marketplace](https://marketplace.visualstudio.com/items?itemName=wayfarer6.rpa-sandbox)에서 **RPA Sandbox**를 설치합니다. [VSIX 0.5.46](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/download/v0.5.46/rpa-sandbox.vsix)을 내려받았다면 **Extensions → Install from VSIX…**로 설치할 수도 있어요. 본인이 관리하는 신뢰할 수 있는 로컬 폴더를 열고 왼쪽 Activity Bar의 **RPA Sandbox** 모니터 아이콘을 누릅니다.
2. **Setup & Diagnostics**에서 **Create Python Environment**를 실행한 다음 **Install Required Python Packages**로 noVNC와 Robot Framework를 준비합니다. Windows는 Python 3.13(64비트), Linux와 macOS는 Python 3.10 이상을 사용합니다. macOS에서 Apple Vision OCR을 사용하려면 Xcode Command Line Tools가 필요해요. 첫 설정에서 패키지나 모델을 내려받을 수 있습니다.
3. 작업 폴더에 `sample-rpa`가 없다면 **Choose Recordings Folder**에서 본인이 관리하는 녹화 폴더를 선택합니다.

활동 표시줄에 모니터 아이콘이 없으면 아래쪽 **…** 메뉴에서 **RPA Sandbox**를 선택하세요. 메뉴가 안 보이면 명령 팔레트(Windows/Linux: **Ctrl+Shift+P**, macOS: **Cmd+Shift+P**)에서 명령 이름을 검색하세요. 구버전의 사이드바에는 **Setup** 또는 **AI Agent**가 표시될 수 있어요.

## 2. 데스크톱을 시작하거나 연결하기

| 상황 | 할 일 |
|---|---|
| 새 Ubuntu 테스트 데스크톱이 필요해요 | Compose를 사용할 수 있는 Docker나 Podman을 켜고 **Start Workspace Container**에서 엔진을 선택합니다. Windows에서는 엔진의 Linux 컨테이너 환경을 사용하세요. 첫 빌드에는 몇 분이 걸릴 수 있고, 준비되면 확장이 VNC 주소를 저장합니다. |
| 이미 VNC 테스트 데스크톱이 있어요 | VNC 서버를 켜고 **Configure VNC Target**에 호스트, 포트, 필요한 경우 VNC 비밀번호를 입력합니다. |

**Check Environment and VNC**로 연결을 확인합니다. 게스트 해상도는 **1920 × 1080**, 화면 배율은 **100%**, 레코더의 **Display Scale**은 **1.0**으로 맞추세요. 연결되지 않으면 데스크톱이 켜져 있는지와 확장이 실행되는 컴퓨터에서 VNC 주소에 접근할 수 있는지 확인합니다.

## 3. Recorder Studio에서 녹화하기

1. 명령 팔레트에서 **RPA Sandbox: Open Recorder Studio**를 실행합니다. 목록이 뜨면 연습에 사용할 워크플로 저장소를 선택하세요. 데스크톱 연결을 기다린 뒤 타일에서 **Focus**, **Take Over** 순서로 눌러 입력을 활성화합니다.
2. 게스트의 텍스트 편집기에서 빈 문서를 먼저 엽니다. **Start Recording**을 누르고 문서에 **RPA Sandbox test**를 입력합니다.
3. **Stop & Review**를 누릅니다. 이름을 **Type a test sentence**로 입력하고 필요하면 컬렉션을 선택한 뒤 **Save Workflow**를 누릅니다. Python·Robot 파일을 저장하며 자동으로 재생하지는 않아요.
4. 화면 조작을 마치면 **Return Control**을 누릅니다. **Focus**와 **Full Screen**은 보기만 바꿉니다. 녹화 도중 연결이 끊겼다면 다시 연결한 뒤 **Review Drafts**를 확인하세요.

Recorder Studio에는 **Integrated Browser**가 있는 신뢰할 수 있는 로컬 VS Code 창과 Python 환경의 noVNC가 필요합니다. Tkinter는 필요 없어요. Integrated Browser가 없다면 **Sandboxes → … → Create Recording**을 사용하세요. 게스트의 빈 편집기를 준비하고 녹화 편집기에서 시작한 뒤 브라우저 noVNC에서 문장을 입력합니다. VS Code에서 **Stop and Save**를 누르고, 재생 전 **Close Web Session**으로 녹화 세션을 닫습니다.

![Recorder Studio에서 실제 Podman 데스크톱을 확대하고 조작하는 화면](media/recorder-studio-focus.jpg)

## 4. 재생하고 결과 확인하기

1. 제어권을 반환했다면 **Take Over**를 다시 누르고, 게스트에서 **같은 편집기의 빈 문서**로 돌아갑니다. Recorder Studio에서 **Test Replay… → Open Replay Console**을 누른 뒤 표시된 링크를 엽니다. Studio를 사용하지 않는다면 **Open Web Console / Replay**를 선택하세요.
2. noVNC 브라우저 사이드바의 **Saved workflow**에서 방금 저장한 녹화를 선택하고 **Run Workflow**를 누릅니다. 게스트가 안 보이면 **Screen**을 사용하세요. 문장이 한 번만 나타나는지 확인합니다. **Workflow completed**는 입력 동작을 끝냈다는 뜻이므로 앱 결과는 실제 화면에서 확인하세요.
3. **Run History → Manual Runs**에서 확장 콘솔의 실행 기록을 볼 수 있습니다. 터미널에서 직접 실행한 기록은 여기에 나타나지 않아요. Studio에서 콘솔을 열었다면 다음 녹화 전에 Studio의 **Close Console Session**을 누릅니다. 사용을 마치면 **Return Control**로 제어권을 반환하세요.

## 다음 단계

- **Collections**에서 관련 녹화를 묶습니다. **Sandboxes → Choose Desktops for Multi-View**는 별도의 2×2 뷰어를 엽니다. 여기서는 **Focus & control**로 조작하고, Recorder Studio에서는 **Take Over**를 따로 누릅니다.
- **Files** 패널은 [지원되는 관리형 데스크톱](toolbar.ko.md#rpa-exchange에서-파일-주고받기)의 noVNC 브라우저 사이드바에 있습니다. VS Code 내부 Recorder Studio에는 없습니다.
- AI 에이전트를 연결할 때는 **Open AI Agent Guide**를 검색하세요. VSIX는 로컬 stdio MCP를 제공하며, [자체 호스팅 MCP 서버](../vps/README.md)는 별도 설정입니다.
- 테스트를 끝냈다면 **Stop Workspace Container**로 정지합니다. 게스트 홈과 녹화 파일은 보존됩니다.
