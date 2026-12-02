# RPA-SANDBOX for AI Agent

**MCP 디렉터리 등록**

[![Glama](https://glama.ai/mcp/servers/wayfarer6/RPA-SANDBOX-for-AI-Agent/badges/score.svg)](https://glama.ai/mcp/servers/wayfarer6/RPA-SANDBOX-for-AI-Agent)
[![Listed on mcpservers.org](https://mcpservers.org/badge.svg)](https://mcpservers.org/servers/wayfarer6/rpa-sandbox-for-ai-agent)
[![Listed on mcp.site](https://mcp.site/badge/rpa-sandbox)](https://mcp.site/servers/rpa-sandbox)

2026년 11월 30일(한국 시간)에 등록 승인을 받았습니다. Glama의 별도 품질 검사 통과 여부와 검색 노출은 확인하지 않았습니다.

## VS Code에서 녹화하기

![VS Code Recorder Studio 멀티뷰에 연결된 실제 Podman 데스크톱 네 개](docs/media/recorder-studio-grid.jpg)

**Recorder Studio**에서 최대 네 개의 VNC 데스크톱을 한 번에 보고, **Focus**로 한 화면을 확대할 수 있습니다. 직접 조작할 때는 **Take Over**, 끝나면 **Return Control**을 누르세요. VS Code에서 동작을 녹화·검토하고 Python·Robot Framework 파일로 저장할 수 있습니다. Tkinter는 필요하지 않습니다.

[Recorder Studio 사용법](docs/guide.ko.md#recorder-studio) · [데스크톱 앱 멀티뷰](docs/guide.ko.md#여러-가상-데스크톱을-22로-보기)

[데스크톱 빠른 시작](docs/quick-start-desktop.ko.md) · [VS Code 빠른 시작](docs/quick-start-vsix.ko.md) · [운영체제별 설치 안내](docs/quickstart.ko.md)

[여러 에이전트와 workspace](docs/multi-workspace.ko.md)
[English](README.md)

**데스크톱 0.1.18** · [Windows, Linux, macOS 다운로드](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/tag/desktop-v0.1.18) · [운영체제별 설치 방법](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/blob/desktop-v0.1.18/docs/quickstart.ko.md). 기본 연결은 로컬 stdio입니다. macOS·Linux에서 인증이 필요한 Streamable HTTP를 쓰려면 [URL 연결 및 선택형 비공개 Tailscale 설정](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/blob/desktop-v0.1.18/vps/DESKTOP-CONNECT.ko.md)을 참고하세요. 화면 없는 Linux 서버는 [셀프 호스팅 VPS 빠른 시작](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/blob/desktop-v0.1.18/vps/README.ko.md)을 참고하세요. [전체 창과 noVNC 사이드바 안내](docs/desktop-app.ko.md) · [OpenBot 스마트폰 조작과 SSH 설정](docs/openbot-ssh-viewer.ko.md)

[Tailscale 없이 같은 Mac에서 OpenBot과 RPA Sandbox 연결하기](docs/openbot-local.ko.md).

[Docker Compose와 GitHub Packages로 RPA MCP 컨테이너 운영하기](integrations/rpa-mcp/container/README.ko.md).
[공유 MCP 서버에서 에이전트별 샌드박스 격리하기](docs/isolated-sandboxes.ko.md).

현재 소스 빌드로 처음 실행할 때는 다음 순서로 진행하세요.

1. Docker Desktop 또는 Podman Desktop을 먼저 켭니다. Welcome에서 **Home → Quick Start → Create an Ubuntu Sandbox**를 누르고 사용할 엔진과 **CPU**를 선택합니다. Python·OCR과 1920 × 1080 테스트 데스크톱을 준비합니다. 첫 다운로드는 몇 분 걸릴 수 있습니다.
2. **Collections → Import Bundled Example**로 예제를 가져오거나 컬렉션 ZIP을 선택합니다. 새로 내보낸 ZIP에는 참조하는 공용 Python 파일도 포함됩니다. **Install Collection Packages**가 활성화되면 실행 전에 해당 컬렉션의 추가 패키지를 설치하세요.
3. **Recordings → Open Web UI**에서 워크플로를 선택하고 시작 조건과 필요한 입력을 확인합니다. Juice Shop 예제에는 별도로 실행 중인 테스트 사이트와 게스트에서 접속할 기본 URL이 필요합니다. ZIP이 웹사이트 서버를 시작해 주지는 않습니다. 브라우저는 가급적 전체화면으로 열고, 툴바가 고정된 상태에서 녹화와 같은 화면 배치를 사용하세요.
4. **Run Workflow**를 누르고 결과를 확인합니다. 화면 검사가 실패하면 재제출하기 전에 현재 페이지를 먼저 확인하세요. 설치 오류는 Welcome의 **Open Latest Log**로 확인합니다. 웹 UI에서 직접 재생할 때 **MCP Server**는 선택 사항이며, AI 에이전트를 연결하려면 데스크톱 연결을 마친 뒤 시작합니다.

[![▶ 저장된 패스키로 로그인](docs/media/passkey-play-ko.jpg)](https://cdn.jsdelivr.net/gh/wayfarer6/RPA-SANDBOX-for-AI-Agent@7130f3976220e2e5b844069d430dfb38776e0102/docs/media/passkey-preview.mp4)

**17초 시연** · 잠금 해제된 KeePassXC에 저장된 패스키로 로그인합니다. RPA가 화면 좌표를 클릭하고, OCR로 로그인 완료를 확인합니다. [▶ 재생](https://cdn.jsdelivr.net/gh/wayfarer6/RPA-SANDBOX-for-AI-Agent@7130f3976220e2e5b844069d430dfb38776e0102/docs/media/passkey-preview.mp4) · [전체 noVNC 시연](docs/guide.ko.md#전체-novnc-시연)

RPA Sandbox는 VNC로 데스크톱 작업을 녹화하고 Python과 Robot Framework로 재생합니다. AI 에이전트는 MCP를 통해 녹화를 찾고, 실행에 필요한 입력을 확인하고, 단계별 자동화를 실행할 수 있습니다. OCR 확인에 실패하면 현재 화면과 실패 단계를 확인해 이어서 처리할 수 있습니다.

## VSIX Welcome에서 컨테이너 샌드박스 시작

**RPA Sandbox → How to Use → Start a workspace sandbox container**에서 workspace와 Docker/Podman을 선택합니다. Ubuntu XFCE 데스크톱이 준비되면 확장이 VNC 주소를 자동으로 설정합니다. 사이드바에서 시작·중지·상태 조회를 할 수 있으며, 게스트 홈은 workspace에 보존됩니다. 데스크톱 앱과 MCP도 같은 workspace 설정을 사용합니다.

Windows에서도 Docker Desktop의 Linux 컨테이너 환경을 이용합니다. 현재 사용자에게 엔진 사용 권한이 있으면 VS Code와 앱을 관리자 권한으로 실행할 필요가 없습니다. 엔진·Compose·WSL의 최초 준비 후 앱이 Compose 명령을 실행합니다. [설정 절차와 MCP 도구](docs/sandbox/workspace.ko.md)

![이전 VS Code Welcome 화면에 표시된 Docker 실행 상태](docs/media/vscode-sandbox-status.png)

## VNC 가상 머신을 샌드박스로 사용

하이퍼바이저가 접속 가능한 VNC 화면을 제공하면 Windows, Linux, macOS 게스트를 RPA Sandbox의 작업용 샌드박스로 연결할 수 있습니다. 앱과 MCP 서버는 호스트에서 실행되고, 녹화·재생은 VNC를 통해 게스트의 화면과 입력을 사용합니다. 내장 Ubuntu 컨테이너도 같은 방식으로 연결됩니다. 저장된 좌표를 재생할 때는 게스트 화면을 녹화 당시의 해상도와 배율에 맞추세요.

```mermaid
flowchart LR
    Agent[AI 에이전트 / MCP 클라이언트] --> App[RPA Sandbox 데스크톱 앱 및 MCP 서버]
    User[사용자 / noVNC 사이드바] --> App
    App -->|화면 읽기 · 포인터/키 입력| VNC[VNC 접속점]
    VNC --> VM[하이퍼바이저 또는 컨테이너]
    VM --> Guest[Windows · Linux · macOS 게스트]
    Guest --> Target[브라우저 또는 대상 앱]
```

**사람이나 프런티어급 LLM이 만든 워크플로를 경량 모델이 그대로 받아 실행할 수 있습니다.** 예를 들어 로그인 워크플로는 사람이 Python으로 직접 작성하거나 noVNC에서 녹화할 수 있습니다. 대형 모델에 좌표 클릭과 로그인 성공 조건을 담은 스크립트 작성을 맡길 수도 있습니다. 작성자가 새 세션에서 재생해 성공을 확인하고 저장하면, 경량 모델은 MCP에서 해당 워크플로를 찾아 이번 실행의 입력값을 전달하고 결과를 읽습니다. 클릭할 위치를 매번 모델에 다시 물을 필요가 없습니다. 화면이 바뀌어 OCR 검증이 실패하면 사람이나 대형 모델이 실패 단계와 현재 화면을 확인해 스크립트를 수정할 수 있습니다.

[noVNC RPA Toolbar 사용법](docs/toolbar.ko.md) · [VS Code Recorder Studio](docs/guide.ko.md#recorder-studio)

Linux와 Windows의 PaddleOCR PP-OCRv5 모델은 **80개 이상의 인식 언어**를 지원해 다양한 언어권의 화면을 검증할 수 있습니다. 대상 화면에 맞춰 `ko`, `en`, `ja`, `zh`, `es`, `ar`, `hi`, `ru` 같은 OCR 언어 코드를 지정하세요. 인식 품질은 선택한 모델과 화면 배치에 따라 달라집니다. [PP-OCRv5 인식 모델](https://paddlepaddle.github.io/PaddleX/latest/en/module_usage/tutorials/ocr_modules/text_recognition.html)

## Beam Free로 실행 검증, 설정 후에는 모델이 처리할 일이 줄어듭니다

**Beam Free**로 MCP에 연결해 Juice Shop 워크플로를 실행했습니다. 한 번 녹화하면 모델은
워크플로를 고르고 결과를 읽습니다. 클릭과 키 입력은 VNC 재생이 처리하고, 결과는 로컬
OCR로 확인합니다. 반복 실행에서 화면마다 이미지를 보내고 다음 조작을 판단하는 일이
줄어들어 경량 모델도 저장된 작업을 실행하는 데 활용할 수 있습니다.

![RPA 테스트 에이전트 3개의 집계 비용이 US$0.00인 OpenCode 화면](docs/media/opencode-rpa-usage.png)

OpenCode 화면에서 RPA 테스트 에이전트 3개의 집계 비용은 **US$0.00**입니다. 토큰은
**캐시 읽기 제외 약 96.48만 개**, **캐시 읽기 포함 약 468.1만 개**입니다. 여러 세션을 합산한
수치이므로, 직접 화면을 조작하는 방식과 비교한 실행당 토큰 절감률은 이 화면에 포함되지 않습니다.

## Codex 또는 Claude용 빠른 설치 프롬프트

아래 문구를 Codex 또는 Claude에 붙여넣으면 로컬 MCP 설치를 요청할 수 있습니다.

```text
이 프로젝트에 공개된 RPA Sandbox MCPB 0.1.45 번들을 설치해줘.
https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/download/v0.5.42/rpa-sandbox.mcpb

호스트가 MCPB를 지원하면 번들을 설치해줘. 직접 등록해야 하면 번들을 풀고
플랫폼에 맞는 OCR 의존성과 Robot Framework가 설치된 Python 가상환경으로
server/server.py를 로컬 stdio MCP 서버로 연결해줘. 플랫폼별 설치는 레포 가이드를 따라줘.
녹화 폴더와 VNC 대상이 이미 설정돼 있으면 재사용하고, 설정이 없으면
examples/juice-shop을 조회용으로 선택한 뒤 사용할 VNC 대상과 게스트에서 접속할 Juice Shop 기본 URL을 물어봐줘.
VNC 비밀번호는 호스트의 보호 설정에 저장해줘.

연결 후 rpa_list_pipelines로 MCP가 응답하는지 확인하고, 찾은 워크플로를
알려줘. 내가 요청할 때까지 워크플로를 재생하지 말아줘.
```

## VS Code 설정

1. [VS Code Marketplace](https://marketplace.visualstudio.com/items?itemName=wayfarer6.rpa-sandbox)에서 설치합니다. 수동으로 설치하려면 [GitHub Releases](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/latest)에서 VSIX를 설치하거나 [로컬에서 빌드](#패키지-빌드)합니다. VS Code 1.102 이상에서 신뢰할 수 있는 작업 영역을 엽니다.
2. **RPA Sandbox → Setup & Diagnostics → Create Python Environment**에서 작업 영역에 `.venv`와 OCR을 준비합니다. 기존 Python 3.10 이상 환경을 선택할 수도 있습니다. **Install Required Python Packages**로 뷰어와 Robot Framework를 설치하고, **Install OCR Packages**에서 CPU 또는 CUDA 백엔드를 설정할 수 있습니다.
3. **Choose Recordings Folder**와 **Configure VNC Target**에서 녹화 폴더와 VNC 대상을 설정합니다. 비밀번호가 없는 서버라면 비밀번호란을 비워 두세요.
4. VNC 게스트를 **1920 × 1080**, **화면 배율 100%**로 맞추고 레코더의 **Display Scale**은 **1.0**으로 설정합니다. VNC 서버는 별도로 시작합니다. 레코더의 로컬 x11vnc 자동 시작은 기본적으로 꺼져 있습니다.
5. **Check Environment and VNC**에서 환경을 점검합니다. **How to Use**에서 설정 안내를 다시 볼 수 있습니다.

## 녹화와 재생

- Integrated Browser가 있는 신뢰할 수 있는 로컬 VS Code 창에서 **RPA Sandbox: Open Recorder Studio**를 실행합니다. **Focus → Take Over → Start Recording → Stop & Review → Save Workflow** 순서로 녹화합니다. 브라우저에서 녹화하려면 **Create Recording**으로 noVNC 레코더를 열 수 있습니다.
- **Collections**에서 Robot 파일의 제목을 볼 수 있습니다. 제목을 클릭하면 Robot 파일이 열리며, 컬렉션 편집 메뉴에서 기존 녹화를 추가하거나 제외할 수 있습니다.
- **Run History**에서 수동 실행과 에이전트 실행을 구분해 봅니다. 메뉴에서 Robot 파이프라인과 실패 기록을 열어 재시도 전 실패 단계와 체크포인트를 확인할 수 있습니다.
- **Set Workflow Input**으로 폴더별 실행 입력을 VS Code 보안 저장소에 저장합니다. 변경 후 MCP 연결을 재시작하세요.

## MCP 연결

[자체 호스팅 Rakazo에서 RPA Sandbox로 CUA 호출 줄이기](docs/rakazo-integration.ko.md) · [English](docs/rakazo-integration.en.md)

VS Code 확장의 로컬 stdio MCP 공급자나 MCPB 설치를 지원하는 별도 클라이언트를 사용합니다. 서비스로 운영하려면 [자체 호스팅 MCP 서버 가이드](vps/README.md)를 확인하세요. Python 인터프리터, 녹화 폴더, VNC 대상을 설정하세요. 같은 빌드와 Python 환경을 사용하는 로컬 클라이언트들은 하나의 서버를 공유하며, 연결별 설정과 입력값은 분리됩니다.

[Juice Shop 예제](examples/juice-shop/README.md)에는 로컬 테스트용 단계별 로그인 파이프라인과 다른 녹화가 있습니다. 녹화 폴더에서 `examples/juice-shop`을 선택하세요. 도구 사용법은 [통합 안내](integrations/rpa-mcp/README.md)와 [번들 에이전트 스킬](integrations/rpa-mcp/skills/rpa-sandbox/SKILL.md)을 참고하세요.

[RPA Bank / Gildong 은행 예제](examples/gildong-bank/README.ko.md)는 한영 은행 실습 앱과 금리 비교 페이지를 제공합니다. Python 3로 두 은행을 실행하고 VNC 데스크톱에서 네트워크로 접속할 수 있습니다.

[한국어 은행 데모 영상](docs/media/gildong-bank/demo.ko.mp4) · [English video](docs/media/gildong-bank/demo.en.mp4) · [스크린샷으로 보는 전체 과정](docs/banking-agents.ko.md) · [Windows·VirtualBox 설정](docs/windows-virtualbox-vnc.ko.md)

금리·해지 손실을 비교하고 유리할 때만 재예치하는 [스마트 예금 이동 시나리오](docs/deposit-strategy.ko.md).


![RPA Sandbox 멀티뷰로 관찰한 두 은행 데스크톱](docs/media/gildong-bank/multiview.png)

**macOS 13 이상**에서는 Xcode Command Line Tools를 설치하세요. MCP 서버는 시작할 때 네이티브 Swift 도구를 빌드하고 **Apple Vision OCR**을 선택합니다. Apple Silicon에서는 Python이 Rosetta에서 실행 중이어도 OCR 도구는 ARM64로 실행됩니다. 장치 선택은 Vision이 맡으며, 지원 언어는 해당 macOS의 `--ocr-host-info` 결과에서 확인할 수 있습니다. Linux와 Windows는 PaddleOCR를 사용합니다.

## 터미널에서 실행

Python 3.10 이상 가상 환경을 만든 뒤 플랫폼에 맞는 의존성을 설치합니다. 데스크톱 GUI에는 Tk가 필요합니다.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python sample-rpa/gui_recorder-v7.py --ocr-host-info
```

저장된 녹화는 `gui_recorder-v7.py --exec-replay path/to/workflow.py`로 실행합니다. 녹화 폴더에는 Python 재생 코드, Robot 파일, 이벤트 로그와 메타데이터가 들어 있습니다. 비밀번호 등 보호 입력은 실행 환경을 통해 전달하세요.

## 패키지 빌드

Node.js와 npm을 설치한 환경에서 `bash integrations/rpa-mcp/build.sh`를 실행하면 `dist/`에 VSIX와 MCPB가 생성됩니다. VSIX만 빌드하려면 `--vsix-only`를 붙이세요.

## 라이선스

RPA Sandbox 자체 코드는 [MIT 라이선스](LICENSE)를 따릅니다. OCR 엔진과 모델, x11vnc,
noVNC에는 각각의 원래 라이선스가 적용됩니다. 출처는 [서드파티 고지](THIRD_PARTY_NOTICES.md)를 참고하세요.
