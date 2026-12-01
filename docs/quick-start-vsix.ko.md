# 빠른 시작: VS Code에서 RPA Sandbox 사용하기

테스트 데스크톱의 빈 편집기에 한 문장을 입력하고, 그 동작을 녹화해 다시 실행해 봅니다. AI 계정이나 별도 웹사이트, 로그인 정보는 필요 없어요.

[English](quick-start-vsix.en.md) · [전체 그림 가이드](guide.ko.md)

## 1. 확장을 설치하고 작업 폴더 하나 준비하기

1. [VS Code Marketplace](https://marketplace.visualstudio.com/items?itemName=wayfarer6.rpa-sandbox)에서 **RPA Sandbox**를 설치하세요. [릴리스의 VSIX 파일](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/latest)이 있으면 **Extensions → Install from VSIX…**로 설치할 수도 있어요. 본인이 관리하는 신뢰할 수 있는 폴더를 연 뒤 왼쪽 Activity Bar의 **RPA Sandbox** 모니터 아이콘을 누릅니다.
2. **Setup & Diagnostics**에서 **Create Python Environment**를 실행한 다음 **Install Required Python Packages**를 실행합니다. Windows에서는 Python 3.13(64비트), macOS와 Linux에서는 Python 3.10 이상을 사용합니다. macOS의 Apple Vision 보조 프로그램에는 Xcode Command Line Tools가 필요합니다. 처음에는 패키지나 OCR 모델을 내려받는 데 시간이 걸릴 수 있어요.
3. 작업 폴더에 `sample-rpa`가 없다면 녹화물을 저장할 폴더를 만들고 **Choose Recordings Folder**에서 선택합니다.

이 가이드는 새 사이드바 기준입니다. 설치된 버전에 **Setup** 또는 **AI Agent**가 보이면 명령 팔레트(Windows/Linux: **Ctrl+Shift+P**, macOS: **Cmd+Shift+P**)에서 아래의 명령 이름을 검색하세요. 새 **Run History** 화면은 업데이트된 확장 빌드에서 볼 수 있어요.

## 2. 사용할 데스크톱 고르기

| 상황 | 할 일 |
|---|---|
| 새 Ubuntu 테스트 데스크톱이 필요해요 | Compose를 사용할 수 있는 Docker나 Podman을 켠 뒤 **Start Workspace Container**를 실행합니다. 처음 빌드가 끝나면 이 작업 공간에 VNC 주소가 자동 저장됩니다. |
| 이미 VNC가 되는 테스트 VM이나 데스크톱이 있어요 | VNC 서버를 켜고 **Configure VNC Target**에서 호스트, 포트, 필요한 경우 비밀번호를 입력합니다. VNC 비밀번호가 없는 서버만 비워 두세요. |

**Check Environment and VNC**로 확인하세요. 연결이 안 되면 데스크톱이 실행 중인지와 호스트·포트가 맞는지 먼저 확인합니다. 게스트 해상도는 **1920 × 1080**, 화면 배율은 **100%**, 레코더의 **Display Scale**은 **1.0**을 사용하세요.

## 3. 첫 동작을 녹화하고 재생하기

1. **Open Web Console / Replay**에서 게스트의 텍스트 편집기로 빈 문서를 열고 **Close Web Session**으로 뷰어를 닫습니다. **Sandboxes** 메뉴에서 **Create Recording**을 누르고, **Type a test sentence** 같은 이름을 붙여 **Start Recording**을 눌러요. 화면이 바로 열리지 않으면 녹화 편집기에서 **Open noVNC in Browser**를 사용합니다.
2. 테스트 데스크톱의 빈 편집기에 **RPA Sandbox test**를 입력하는 동작을 녹화한 뒤 **Stop and Save**를 누릅니다. 연습 녹화에는 실제 비밀번호를 입력하지 마세요.
3. 녹화를 마친 뒤 **Open Web Console / Replay**를 엽니다. 녹화 세션이 아직 열려 있으면 먼저 **Close Web Session**을 누르세요. 게스트의 같은 편집기에서 화면 배치가 같은 새 빈 문서를 열고 저장한 스크립트를 재생합니다. 게스트 화면에 문장이 나타나는지 확인하세요.
4. **Run History → Manual Runs**에서 확장의 재생 콘솔로 실행한 기록을 찾아보세요. 행을 펼치면 단계별 결과를 볼 수 있습니다. 실행자 정보가 없는 예전 기록은 **Unknown**으로 표시될 수 있고, 외부 터미널에서 스크립트를 직접 실행한 기록은 여기에 추가되지 않아요.

![수동 및 에이전트 예시 실행 기록을 보여주는 RPA Sandbox 새 사이드바](media/vscode-run-history.png)

## 그다음에 할 일

- **Collections**에서 관련 녹화를 묶을 수 있어요.
- 데스크톱을 여러 개 준비했다면 **Sandboxes**의 **Choose Desktops for Multi-View**로 한 번에 엽니다. **Focus & control**을 누른 화면만 마우스와 키보드로 조작할 수 있어요.
- AI 에이전트를 붙이고 싶을 때만 **Run History** 메뉴나 명령 팔레트에서 **Open AI Agent Guide**를 여세요. 녹화와 수동 재생에는 MCP가 필요 없어요.
- 새로 만든 컨테이너의 사용을 마쳤다면 **Stop Workspace Container**로 정지하세요. 게스트 홈과 녹화 파일은 작업 공간에 남습니다.
