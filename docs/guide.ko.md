# RPA Sandbox 사용 가이드


Windows 환경 설정은 **Python 3.13 (64비트)**을 자동 검색하고 작업 폴더의 `.venv` 인터프리터만 사용합니다. 기존 `.venv`가 다른 버전이면 백업 후 다시 만듭니다. [Python 설치 파일(.exe)](https://www.python.org/ftp/python/3.13.16/python-3.13.16-amd64.exe)을 받아 pip와 Tcl/Tk를 포함하여 설치하세요. VS Code에서는 **Setup → Create Python Environment**를 누릅니다. Windows에서는 전역 Python을 작업 인터프리터로 지정하지 않습니다.

Windows MCP도 절대 경로의 `RPA_WORKSPACE`(번들의 Workspace 설정)가 필요합니다. 시작 시 Python 3.13을 찾아 호환되지 않는 환경을 백업하고 의존성을 설치한 뒤 `.venv/Scripts/python.exe`로만 실행합니다. 설치 로그는 `config/python-setup.log`에 저장됩니다.

[VSIX Welcome에서 workspace 컨테이너 시작하기](sandbox/workspace.ko.md)
[noVNC RPA Toolbar 사용법](toolbar.ko.md) · [Tkinter Recorder GUI 사용법](recorder-gui.ko.md)

[English](guide.en.md) · [프로젝트 README](../README.ko.md)

VNC 대상을 준비하고 VS Code 확장이나 **Recorder GUI**로 녹화한 뒤, Robot Framework와 MCP로 검증 가능한 작업을 재생하는 방법입니다.

[한국어·영어 자막 영상 · 1분 9초](media/robot-vnc-setup.mp4)

## 전체 noVNC 시연

게스트 화면과 오른쪽 RPA Toolbar를 함께 녹화했습니다. 한국어·영어 자막이 있으며 공개본에서는 개인 식별 정보를 가렸습니다.

| 시나리오 | 전체 영상 | 확인할 내용 |
| --- | --- | --- |
| KeePassXC | [▶ 0:25](https://cdn.jsdelivr.net/gh/wayfarer6/RPA-SANDBOX-for-AI-Agent@7130f3976220e2e5b844069d430dfb38776e0102/docs/media/passkey-full.mp4) · [MP4](media/passkey-full.mp4) | KeePassXC에서 사이트를 확인하고 저장된 패스키로 인증한 뒤 로그인 성공 화면을 확인합니다. |
| AltoroJ | [▶ 1:22](https://cdn.jsdelivr.net/gh/wayfarer6/RPA-SANDBOX-for-AI-Agent@7130f3976220e2e5b844069d430dfb38776e0102/docs/media/altoroj-full.mp4) · [MP4](media/altoroj-full.mp4) | 좌표 클릭으로 로그인하고 잔액을 조회합니다. 당좌에서 저축으로 $1.00을 이체한 뒤 영수증과 양쪽 거래 내역을 대조합니다. |
| Juice Shop | [▶ 0:30](https://cdn.jsdelivr.net/gh/wayfarer6/RPA-SANDBOX-for-AI-Agent@7130f3976220e2e5b844069d430dfb38776e0102/docs/media/juice-shop-full.mp4) · [MP4](media/juice-shop-full.mp4) | 로그인 폼에서 시작해 계정 메뉴의 이메일과 Logout을 확인합니다. |

## 1. 대상 데스크톱 준비

처음 설치할 때는 [UTM·VirtualBox VM 만들기](sandbox/vm.ko.md), [자동 로그인과 절전 설정](sandbox/guest.ko.md), [Podman·Docker 데스크톱 만들기](sandbox/container.ko.md)를 참고하세요.

[Juice Shop 데모 영상](media/juice-shop-demo.mp4)은 **Oracle VirtualBox의 Debian 13 게스트**에서 Firefox를 실행한 모습을 담고 있습니다. RPA Sandbox는 VirtualBox의 VNC 접속점으로 게스트를 조작합니다. Juice Shop은 게스트가 접속할 수 있는 로컬 테스트 환경에서 실행했습니다.

- VM과 VNC 서버를 시작합니다. RPA Sandbox 확장이나 MCP가 실행되는 호스트에서 접근할 수 있는 주소와 포트를 사용하세요. VS Code 원격 작업 영역에서는 확장이 다른 호스트에서 실행될 수 있습니다.
- 게스트 화면을 **1920 × 1080**, 화면 배율을 **100%**로 맞추고, 레코더의 **Display Scale**은 **1.0**으로 설정합니다. 브라우저 줌과 창 위치도 녹화 때와 맞춥니다.
- 대상 앱을 열고 처음 실행 안내, 번역 팝업, 비밀번호 저장창 등 폼을 가리거나 이동시키는 요소를 정리합니다. Juice Shop의 **Open login** 예제는 GNOME의 **명령 실행** 단축키로 Firefox를 시작합니다.
- VNC 설정에는 VNC 접속 비밀번호를 입력합니다. Juice Shop 계정의 이메일과 비밀번호는 워크플로 실행 시 별도로 받습니다.

## 2. VS Code 확장 설정

1. **Extensions → Install from VSIX…**로 VSIX를 설치합니다. 신뢰할 수 있는 작업 영역을 열고 Activity Bar에서 **RPA Sandbox → Setup**을 선택합니다.
2. **Create Python Environment**로 현재 작업 영역의 `.venv`를 만들거나 재사용하고 OCR을 준비합니다. 기존 Python 3.10 이상 환경이 있다면 **Select Python Interpreter**로 선택합니다.
3. **Install Required Python Packages**로 웹 뷰어와 Robot Framework를 설치합니다. OCR을 다시 설치하거나 CPU·CUDA 백엔드를 바꾸려면 **Install OCR Packages**를 사용합니다. CUDA 메모리가 부족하면 CPU로 전환하며, 처음 실행할 때 모델을 다운로드할 수 있습니다.
4. **Choose Recordings Folder**에서 저장 폴더를 지정합니다. 데모 컬렉션을 쓰려면 `examples/juice-shop`을 선택하세요. **Configure VNC Target**에서 호스트와 포트, 비밀번호를 설정합니다. 비밀번호가 없는 서버라면 입력란을 비운 채 Enter를 누릅니다.
5. **Check Environment and VNC**로 환경을 점검합니다. 확장 안의 설정 안내는 **How to Use**에서 다시 열 수 있습니다.

![VS Code의 RPA Sandbox Setup, Collections, AI Agent 화면](media/vscode-sidebar.png)

**macOS 13 이상**에서는 MCP를 시작하기 전에 Xcode Command Line Tools를 설치하세요. 처음 시작할 때 네이티브 Apple Vision 도구를 빌드하며, Apple Silicon에서는 ARM64로 실행합니다. 지원 언어는 `--ocr-host-info`로 확인하세요.

## 3. 워크플로 녹화

1. 사이드바에서 **Create Recording**을 선택합니다. 제목, 목적, 대상 앱, 실행 전 조건을 작성하고 사용할 컬렉션을 선택합니다. 새 그룹은 **Collections → Create Collection**에서 만듭니다.
2. 편집기의 **Start Recording**을 누르면 noVNC 웹 툴바가 열립니다. 한 번에 하나의 작업 단계를 녹화하고 창 배치를 유지하세요.
3. 계정 정보가 필요한 경우 대상 필드에 초점을 둔 상태에서 웹 툴바의 **Start Credential Input**을 선택합니다. 변수명을 정한 뒤 게스트 화면에 값을 입력하고, 다음 동작 전에 보호 입력을 끝냅니다. 녹화에는 값 대신 변수 참조가 저장됩니다.
4. **Drag OCR Region**으로 폼 라벨이나 로그인 후 표시되는 항목의 범위를 지정합니다. 텍스트가 보일 때 OCR 결과를 확인한 뒤 저장하세요. 앱이 화면 키보드를 쓰면 해당 영역과 재생 일시정지 조건을 지정할 수 있습니다.
5. VS Code 녹화 편집기로 돌아와 **Stop and Save**를 누릅니다. 저장 폴더에서 Python 재생, Robot 파일, `events.jsonl`, `meta.json`을 확인합니다. **Collections**는 Robot의 `Metadata    Title`과 `Metadata    Description`을 읽습니다.

## 4. 데스크톱 Recorder GUI 사용

VS Code 사이드바의 **Open Recorder GUI**로 실행합니다. 확장이 실행되는 호스트에는 그래픽 환경과 Tkinter가 필요합니다. Debian에서 직접 실행하려면 Tk를 설치하고, 선택한 Python 환경에서 `python3 sample-rpa/gui_recorder-v7.py --gui --base-dir sample-rpa`를 실행하세요.

![Juice Shop 제출 스크립트를 선택한 Recorder GUI. 계정 입력란은 비어 있습니다.](media/recorder-gui.png)

| 화면 영역 | 사용 방법 |
|---|---|
| **Target VNC Server** | VNC 주소, 포트, 비밀번호, 표시 배율, 재생 속도와 OCR 재시도 횟수를 입력합니다. 로컬 x11vnc 자동 시작은 기본적으로 꺼져 있습니다. |
| **Replay Script (.py)** | 목록에서 녹화를 선택하거나 Python 파일을 찾아 엽니다. 재생 전에 제목, 실행 조건과 계정 입력란을 확인합니다. |
| **Script Metadata & Index** | 제목, 설명, 대상 앱, 태그와 사전 조건을 적습니다. VS Code 컬렉션에 표시할 제목은 Robot 파일의 메타데이터에서 관리합니다. |
| **Script Variables** | 이번 재생에 필요한 값을 입력합니다. 비밀번호 필드는 GUI에서 가려집니다. |
| **Start Recording**, **Stop Recording**, **Connect Screen** | 녹화를 시작하거나 종료합니다. 게스트 화면과 OCR·보호 입력 웹 툴바는 **Connect Screen**으로 엽니다. |
| **Replay Selected**, **Logs** | 선택한 작업을 재생하고 진행 상태나 OCR 오류를 확인합니다. 실행 장면을 보려면 **Open Screen on Replay**를 선택합니다. |

## 5. Robot과 MCP로 실행

**AI Agent → Browse Robot Pipelines**에서 순서를 확인하고 **Recent Runs**에서 단계별 성공, 실패, 건너뜀을 봅니다. MCP는 VS Code 확장 또는 MCPB를 지원하는 클라이언트에서 사용할 수 있습니다. 같은 Python 환경과 녹화 폴더를 선택하세요.

Juice Shop 데모는 로그인 화면을 열고, OCR로 입력 필드를 확인한 다음, 실행 시 받은 이메일·비밀번호를 입력하고 **Enter**를 한 번 누릅니다. 마지막으로 **Account → Logout**이 보이는지 OCR로 검증합니다. 단계 목록과 입력 변수는 [예제 안내](../examples/juice-shop/README.md)에 있습니다.

- 반복 실행에 쓸 값은 **Set Workflow Input**에 저장한 뒤 MCP 연결을 다시 엽니다. 1회 실행에 쓸 값은 에이전트가 `runtime_values`로 전달할 수 있습니다. MCP 호스트가 일반 호출 인자를 기록할 수 있으므로 에이전트는 비밀번호를 그렇게 전달하기 전에 사용자 동의를 받습니다.
- 실패하면 단계 이름과 OCR 영역을 확인하고 실제 화면을 봅니다. 제출 동작이 완료됐더라도 로그인 상태가 확인될 때까지 재제출 여부를 결정하지 마세요.
- 수정이 필요하면 실패 단계를 검토하고 교체 녹화를 만든 뒤 MCP에서 승인합니다. 실제 화면 상태를 확인한 후 해당 단계부터 재개합니다. 작업이 연 창과 탭은 실행 결과를 확인한 뒤 닫을지 결정할 수 있습니다.

## Debian 13과 VirtualBox VNC 데모

[![Debian 13 VirtualBox 게스트의 Juice Shop 로그인 데모](media/juice-shop-demo.jpg)](media/juice-shop-demo.mp4)

[데모 영상 보기(MP4, 2분 38초)](media/juice-shop-demo.mp4) · [한국어 상세 가이드](guide.ko.md) · [English guide](guide.en.md)

VS Code와 MCP에서 저장된 Juice Shop 작업을 불러와 **VirtualBox VNC**로 연결된 **Debian 13 게스트**의 Firefox에서 재생했습니다. **0:40**쯤에는 입력 후 로그인 폼에 머무르는 기존 제출 문제가 보입니다. **2:00**쯤 게스트 바탕화면에서 다시 재생해 Firefox를 열고, **2:21**쯤 수정된 흐름이 비밀번호 필드에서 제출합니다. **2:30**쯤 **Account → Logout** 메뉴로 로그인 성공을 확인합니다. 공개용 영상에서는 계정 입력을 가리고 채팅 영역과 음성을 제외했습니다.

## AltoroJ 모의 은행 데모

에이전트가 은행 화면에서 계좌를 조회하고 이체 폼을 작성합니다. 검토를 마친 뒤 제출하면 OCR로 완료 문구를 읽고 출금·입금 거래 ID를 대조합니다. [실행 가이드](../examples/altoroj/README.ko.md) · [이체 영상](media/altoroj-collection.mp4)
