# RPA Sandbox 데스크톱 앱

> **Windows·Linux 0.1.19부터:** 새 Electron 설치본에 Python이 포함돼 있습니다. [Electron 설치 및 기존 녹화 열기](quick-start-desktop.ko.md#electron에서-첫-녹화)를 참고하세요. 아래 기존 앱 안내는 macOS와 이전 설치본에 적용됩니다.

[데스크톱 빠른 시작](quick-start-desktop.ko.md) · [운영체제별 설치](quickstart.ko.md) · [English](desktop-app.en.md)

데스크톱 앱은 VS Code 없이 사용할 수 있습니다. VS Code 확장을 설치했다면 [VS Code 빠른 시작](quick-start-vsix.ko.md)을 보세요. 데스크톱 앱은 자체 레코더와 브라우저 noVNC를 사용합니다. VS Code 내부 **Recorder Studio**와는 별도입니다.

## 설치와 첫 실행

[Desktop 0.1.19 설치 파일](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/tag/desktop-v0.1.19)에서 macOS용 DMG를 선택하세요. macOS와 구형 앱의 Python 및 Tkinter 준비 과정은 [운영체제별 안내](quickstart.ko.md)를 참고하세요. Windows와 Linux의 현재 설치본은 [Electron 빠른 시작](quick-start-desktop.ko.md)을 따르세요.

1. **Home → Quick Start**에서 **Create an Ubuntu Sandbox** 또는 **Connect an Existing Desktop**을 고릅니다. 두 방식 모두 [첫 녹화 안내](quick-start-desktop.ko.md)에 있습니다.
2. **Settings & Diagnostics → General**에서 작업 폴더와 녹화 폴더를 선택합니다. 필요하면 **Set Up Environment**로 작업 폴더의 `.venv`에 Python 패키지를 준비합니다. 기존 데스크톱은 **Advanced**에서 VNC 주소를 넣고 **Save and Test**를 누릅니다. 비밀번호는 현재 앱 세션에서만 사용합니다. 점검은 연결 여부를, 화면을 실제로 열 때는 인증도 확인합니다.
3. **Sandboxes**에서 선택한 작업 폴더의 화면 상태를 봅니다. 관리형 Ubuntu 샌드박스에는 Docker 또는 Podman과 지원되는 그래픽 모드를 선택하세요. **Open Desktop**은 noVNC를 열고, **Open 2x2 Multi-View**는 실행 중인 화면을 처음에 보기 전용으로 보여 줍니다.
4. **Workflows**에서 **New Collection**이나 **Import ZIP**을 사용하고, **Export ZIP**으로 컬렉션을 공유합니다. **Run History**에서 **Manual**, **Agents**, **Unknown**으로 실행 기록을 확인할 수 있습니다.

설정이 막히면 **Settings & Diagnostics → Diagnostics → Run Checks**를 실행하세요. 점검은 컨테이너를 시작하거나 설정을 바꾸지 않습니다.

## AI 앱 연결(선택 사항)

- **Agent Connection → On this computer**는 네트워크 주소를 공개하지 않고 로컬 stdio를 제공합니다. **Start Server**를 누른 뒤 **Copy Codex Configuration** 또는 **Copy MCP Client JSON**을 사용합니다. 앱과 서버를 켜 두고 연결한 클라이언트에서 도구 목록을 확인하세요.
- **Agent Connection → Connect by URL**은 별도의 인증된 Streamable HTTP 서비스입니다. **Start HTTP**, **Check Locally**, **Copy URL**, **Copy HTTP Token**을 사용합니다. 처음에는 **Allow approved replay and screen access**를 끄고 도구 조회만 확인하세요. 로컬 확인이 성공해도 클라이언트가 있는 컴퓨터에서 접속된다는 뜻은 아닙니다. HTTP를 시작하기 전 로컬 stdio를 중지해야 합니다.
- 같은 Mac의 loopback HTTP 사용 예는 [OpenBot 연결](integrations/openbot/openbot-local.ko.md), 데스크톱 앱과 별도의 서버 배포는 [자체 호스팅 VPS 가이드](../vps/README.md), 에이전트별 UUID·토큰은 [격리 샌드박스 안내](sandbox/isolated-sandboxes.ko.md)를 보세요.

## 전체 noVNC 화면과 사이드바

**Open Desktop** 또는 **Settings & Diagnostics → Advanced → Open Web UI**를 누르면 왼쪽에 VNC 게스트 화면, 오른쪽에 **RPA Toolbar**가 보입니다. 아래의 이전 Linux AppImage 캡처에서는 게스트 Firefox가 Juice Shop의 Orange 검색 결과를 보여 주고, 사이드바에는 `Juice Shop | Search Orange` 녹화가 선택돼 있습니다.

![브라우저 전체 창: 왼쪽의 Juice Shop VNC 화면과 오른쪽 RPA Toolbar의 재생 스크립트·입력 변수·메타데이터](media/desktop/desktop-novnc-full.png)

- **Screen**으로 게스트 화면을 연결합니다. 화면에서 클릭하거나 입력한 동작을 녹화할 수 있습니다.
- **Saved workflow**에서 녹화를 고르고 **Workflow inputs**를 채운 뒤 **Run Workflow**를 누릅니다. 먼저 녹화 시작 화면으로 돌아가세요. 실행 중에는 Pause·Resume·Stop으로 상태를 제어합니다.
- **Script Info & Index**에서 제목, 설명, 대상 앱, 시작 조건을 확인하고 메타데이터를 저장합니다.
- 녹화할 때는 자격 증명을 변수로 지정하고 OCR 영역을 추가해 재생 결과를 검증합니다. 자세한 조작은 [noVNC RPA Toolbar 안내](toolbar.ko.md)에 있습니다.

## 예제 컬렉션을 VNC로 재생하기

동봉된 `juice-shop.zip`을 **Workflows → Import ZIP**으로 가져옵니다. VNC 게스트의 화면을 **1920×1080, 배율 100%**로 맞추고 Juice Shop에 접근할 수 있게 합니다. 예제의 URL 입력에는 호스트가 아니라 **VNC 게스트에서 접속 가능한 주소**를 사용합니다.

이전 Linux AppImage 검수에서는 AppImage에 포함된 MCP 서버로 **Dismiss welcome dialog**, **Search Apple**, **Search Orange**를 순서대로 실행했습니다. 세 단계 모두 종료 코드 0이었고, 게스트 화면에서 검색 결과와 OCR 확인을 검증했습니다. 로그인·가입 예제에는 별도의 실행 입력과 계정 정보가 필요합니다.

## VNC 샌드박스 연결

앱은 VNC 접속점을 통해 화면을 읽고 포인터·키 입력을 보냅니다. 따라서 VNC를 제공하는 하이퍼바이저의 Windows, Linux, macOS 게스트를 작업용 샌드박스로 연결할 수 있습니다. 녹화와 재생에는 대상 화면의 해상도와 배치가 맞아야 합니다. 연결 구조는 [README 다이어그램](../README.ko.md#vnc-가상-머신을-샌드박스로-사용)을 참고하세요.
