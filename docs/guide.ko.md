# RPA Sandbox 사용 가이드


[두 에이전트 은행 데모](examples/banking-agents.ko.md) · [Windows·VirtualBox·무료 VNC 설정과 VM 라이선스](sandbox/windows-virtualbox-vnc.ko.md)

Windows 환경 설정은 **Python 3.13 (64비트)**을 자동 검색하고 작업 폴더의 `.venv` 인터프리터를 사용합니다. Desktop 앱에서 **Reuse Ready Environment…**를 선택한 경우에는 지정한 워크스페이스의 준비된 `.venv`를 재사용합니다. 기존 `.venv`가 다른 버전이면 백업 후 다시 만듭니다. [Python 설치 파일(.exe)](https://www.python.org/ftp/python/3.13.16/python-3.13.16-amd64.exe)을 받아 pip와 Tcl/Tk를 포함하여 설치하세요. VS Code에서는 **Setup & Diagnostics → Create Python Environment**를 누릅니다. Windows에서는 전역 Python을 작업 인터프리터로 지정하지 않습니다.

Windows MCP도 절대 경로의 `RPA_WORKSPACE`(번들의 Workspace 설정)가 필요합니다. 시작 시 Python 3.13을 찾아 호환되지 않는 환경을 백업하고 의존성을 설치한 뒤 `.venv/Scripts/python.exe`로만 실행합니다. 설치 로그는 `config/python-setup.log`에 저장됩니다.

[VSIX Welcome에서 workspace 컨테이너 시작하기](sandbox/workspace.ko.md)
[noVNC RPA Toolbar 사용법](toolbar.ko.md) · [VS Code Recorder Studio](#recorder-studio)

[English](guide.en.md) · [프로젝트 README](../README.ko.md)

VNC 대상을 준비하고 VS Code 확장이나 **Recorder GUI**로 녹화한 뒤, Robot Framework와 MCP로 검증 가능한 작업을 재생하는 방법입니다.

[한국어·영어 자막 영상 · 1분 9초](media/sandbox/robot-vnc-setup.mp4)

## 전체 noVNC 시연

게스트 화면과 오른쪽 RPA Toolbar를 함께 녹화했습니다. 한국어·영어 자막이 있으며 공개본에서는 개인 식별 정보를 가렸습니다.

| 시나리오 | 전체 영상 | 확인할 내용 |
| --- | --- | --- |
| KeePassXC | [▶ 0:25](https://cdn.jsdelivr.net/gh/wayfarer6/RPA-SANDBOX-for-AI-Agent@7130f3976220e2e5b844069d430dfb38776e0102/docs/media/passkey-full.mp4) · [MP4](media/passkeys/passkey-full.mp4) | KeePassXC에서 사이트를 확인하고 저장된 패스키로 인증한 뒤 로그인 성공 화면을 확인합니다. |
| AltoroJ | [▶ 1:22](https://cdn.jsdelivr.net/gh/wayfarer6/RPA-SANDBOX-for-AI-Agent@7130f3976220e2e5b844069d430dfb38776e0102/docs/media/altoroj-full.mp4) · [MP4](media/altoroj/altoroj-full.mp4) | 좌표 클릭으로 로그인하고 잔액을 조회합니다. 당좌에서 저축으로 $1.00을 이체한 뒤 영수증과 양쪽 거래 내역을 대조합니다. |
| Juice Shop | [▶ 0:30](https://cdn.jsdelivr.net/gh/wayfarer6/RPA-SANDBOX-for-AI-Agent@7130f3976220e2e5b844069d430dfb38776e0102/docs/media/juice-shop-full.mp4) · [MP4](media/juice-shop/juice-shop-full.mp4) | 로그인 폼에서 시작해 계정 메뉴의 이메일과 Logout을 확인합니다. |

## 1. 대상 데스크톱 준비

처음 설치할 때는 [UTM·VirtualBox VM 만들기](sandbox/vm.ko.md), [자동 로그인과 절전 설정](sandbox/guest.ko.md), [Podman·Docker 데스크톱 만들기](sandbox/container.ko.md)를 참고하세요.

[Juice Shop 데모 영상](media/juice-shop/juice-shop-demo.mp4)은 **Oracle VirtualBox의 Debian 13 게스트**에서 Firefox를 실행한 모습을 담고 있습니다. RPA Sandbox는 VirtualBox의 VNC 접속점으로 게스트를 조작합니다. Juice Shop은 게스트가 접속할 수 있는 로컬 테스트 환경에서 실행했습니다.

- VM과 VNC 서버를 시작합니다. RPA Sandbox 확장이나 MCP가 실행되는 호스트에서 접근할 수 있는 주소와 포트를 사용하세요. VS Code 원격 작업 영역에서는 확장이 다른 호스트에서 실행될 수 있습니다.
- 게스트 화면을 **1920 × 1080**, 화면 배율을 **100%**로 맞추고, 레코더의 **Display Scale**은 **1.0**으로 설정합니다. 브라우저 줌과 창 위치도 녹화 때와 맞춥니다.
- 대상 앱을 열고 처음 실행 안내, 번역 팝업, 비밀번호 저장창 등 폼을 가리거나 이동시키는 요소를 정리합니다. Juice Shop의 **Open login** 예제는 GNOME의 **명령 실행** 단축키로 Firefox를 시작합니다.
- VNC 설정에는 VNC 접속 비밀번호를 입력합니다. Juice Shop 계정의 이메일과 비밀번호는 워크플로 실행 시 별도로 받습니다.

## 2. VS Code 확장 설정

1. **Extensions → Install from VSIX…**로 VSIX를 설치합니다. 신뢰할 수 있는 작업 영역을 열고 Activity Bar에서 **RPA Sandbox → Setup & Diagnostics**를 선택합니다.
2. **Create Python Environment**로 현재 작업 영역의 `.venv`를 만들거나 재사용하고 OCR을 준비합니다. 기존 Python 3.10 이상 환경이 있다면 **Select Python Interpreter**로 선택합니다.
3. **Install Required Python Packages**로 웹 뷰어와 Robot Framework를 설치합니다. OCR을 다시 설치하거나 CPU·CUDA 백엔드를 바꾸려면 **Install OCR Packages**를 사용합니다. CUDA 메모리가 부족하면 CPU로 전환하며, 처음 실행할 때 모델을 다운로드할 수 있습니다.
4. **Choose Recordings Folder**에서 저장 폴더를 지정합니다. 데모 컬렉션을 쓰려면 `examples/juice-shop`을 선택하세요. **Configure VNC Target**에서 호스트와 포트, 비밀번호를 설정합니다. 비밀번호가 없는 서버라면 입력란을 비운 채 Enter를 누릅니다.
5. **Check Environment and VNC**로 환경을 점검합니다. 확장 안의 설정 안내는 **How to Use**에서 다시 열 수 있습니다.

![VS Code의 RPA Sandbox Setup, Collections, AI Agent 화면](media/vscode/vscode-sidebar.png)

**macOS 13 이상**에서는 MCP를 시작하기 전에 Xcode Command Line Tools를 설치하세요. 처음 시작할 때 네이티브 Apple Vision 도구를 빌드하며, Apple Silicon에서는 ARM64로 실행합니다. 지원 언어는 `--ocr-host-info`로 확인하세요.

## 여러 가상 데스크톱을 2×2로 보기

이전 Windows 11 스크린샷은 Podman CPU 컨테이너 다섯 개를 실제로 연결하고 조작한 화면입니다. 현재 메뉴 위치는 아래 절차를 따르세요.

RPA Sandbox의 Multi-View는 등록된 VNC 데스크톱을 한 페이지에 최대 네 개씩 보여 줍니다. 화면을 클릭하면 해당 데스크톱을 크게 보고 조작할 수 있습니다. 다섯 개 이상 등록하면 **Previous / Next**로 다음 네 화면을 볼 수 있습니다.

멀티뷰를 여는 것만으로 컨테이너가 새로 만들어지지는 않습니다. 각 워크스페이스에 연결할 가상 데스크톱을 먼저 시작하세요. 서로 다른 화면 네 개를 보려면 네 워크스페이스의 VNC 대상도 서로 달라야 합니다.

### Desktop 앱

처음이라면 [데스크톱 Quick Start](quick-start-desktop.ko.md)에서 첫 녹화와 재생을 따라 해보세요.

1. **Settings & Diagnostics → General → Workspace folder → Browse…**에서 사용할 워크스페이스 폴더를 선택합니다. 선택한 폴더는 등록 목록에 남습니다.
2. 처음 사용하는 환경이라면 **Set Up Environment**를 실행합니다. 이미 준비된 환경을 재사용하는 방법은 아래를 참고하세요.
3. **Sandboxes**를 엽니다.
4. **Active Desktop**에서 원하는 워크스페이스를 선택합니다. 목록에는 `#번호 이름 · 호스트:포트 (상태)`가 표시됩니다.
5. **Container engine**과 **Graphics**를 선택한 뒤 **Start Sandbox**를 누릅니다. 기존과 같이 Ubuntu XFCE 관리형 데스크톱을 준비합니다.
6. **Open Desktop**는 선택한 워크스페이스의 개별 화면을 엽니다. **Open 2x2 Multi-View**는 등록된 데스크톱들을 모아 보여 줍니다.

문제가 있으면 **Settings & Diagnostics → Diagnostics**에서 설정을 바꾸지 않고 상태를 점검할 수 있어요. **Workflows**에서는 컬렉션을 추가·편집·삭제하거나 아이콘을 지정할 수 있습니다. 컬렉션에서 항목을 제거해도 원본 녹화는 남습니다.

**Sandboxes → Open 2x2 Multi-View**를 누르면 아래처럼 첫 네 화면이 함께 열립니다. 각 타일의 **Connected**와 서로 다른 이름·포트를 확인하세요. 오른쪽 위 `5 desktops`는 전체 등록 수이며, 아래 `Page 1 of 2`는 현재 페이지입니다.

![Windows에서 서로 다른 VNC 대상 네 개를 동시에 연결한 첫 페이지](media/multiview-four-desktops.png)

워크스페이스를 전환해도 다른 워크스페이스의 레코더 창은 유지됩니다. **Stop**은 현재 선택한 워크스페이스의 컨테이너를 중지합니다. 다른 화면을 중지하려면 먼저 Active Desktop에서 대상을 확인하세요.

#### Python과 OCR 환경을 다시 설치하지 않고 네 화면 준비하기

첫 번째 워크스페이스에서 환경 준비를 완료했다면 나머지 워크스페이스는 같은 Python 및 OCR 환경을 사용할 수 있습니다.

예를 들어 첫 번째 폴더가 `C:\Users\USER\RPA-Sandbox`라면 다음과 같이 진행합니다.

1. **Settings & Diagnostics → General → Workspace folder → Browse…**에서 두 번째 폴더를 선택하거나 만듭니다. 예: `C:\Users\USER\RPA-Sandbox-2`.
2. **Reuse Ready Environment…**를 누르고 이미 **Ready**인 첫 번째 워크스페이스 `C:\Users\USER\RPA-Sandbox`를 선택합니다.
3. 공유 환경이 Ready로 표시되는지 확인합니다. Python 패키지와 OCR 모델을 다시 설치할 필요가 없습니다.
4. **Sandboxes → Podman Desktop → CPU → Start Sandbox**를 누릅니다.
5. 세 번째와 네 번째 폴더도 같은 순서로 준비합니다.
6. **Open 2x2 Multi-View**를 누릅니다.

공유하는 것은 Python 실행 환경과 OCR 모델입니다. 각 워크스페이스의 녹화, 컨테이너, 가상 데스크톱 파일은 독립적으로 유지됩니다. 환경을 제공하는 첫 번째 폴더의 `.venv`를 삭제하거나 이동하면 이를 사용하는 워크스페이스에서도 환경을 사용할 수 없게 됩니다.

컨테이너마다 CPU와 메모리는 별도로 사용합니다. 환경 재사용은 설치와 모델 다운로드를 줄이는 기능이며, 네 컨테이너의 메모리를 하나로 합치는 기능은 아닙니다.

### VS Code 확장 프로그램

1. VS Code에서 사용할 폴더들을 워크스페이스에 추가합니다. **RPA Sandbox → Workspace Connections → Add workspace folder**에서도 추가할 수 있습니다.
2. 각 폴더의 Python 환경과 VNC 대상을 준비합니다. 컨테이너를 쓴다면 해당 워크스페이스의 **Start container**를 실행합니다.
3. **Sandboxes**의 격자 버튼(**Choose Desktops for Multi-View**)에서 실행 중인 대상을 고릅니다.
4. 명령 팔레트에서는 **RPA Sandbox: Open 2x2 Multi-View**를 실행합니다.
5. **Workspace Connections**의 각 카드에 있는 **Open Web UI**는 해당 화면에 초점을 맞춘 멀티뷰를 엽니다.

아래는 이전 VS Code 화면입니다. 메뉴 위치는 현재 버전과 다를 수 있습니다.

![이전 VS Code 사이드바의 Open 2x2 Multi-View 메뉴](media/multiview/multiview-vsix-menu.png)

Desktop 앱의 등록 목록과 VS Code에서 연 폴더 목록은 각각의 진입점에서 사용합니다. VS Code에서는 필요한 폴더를 워크스페이스에 추가했는지 확인하세요.

### 화면 조작과 다음 페이지

- **2×2 보기:** 네 화면은 보기 전용입니다. 미리보기 위에서 클릭해도 대상 앱에 클릭이 바로 전달되지 않습니다.
- **Focus & control / 화면 클릭:** 선택한 화면이 크게 표시되고 마우스·키보드 조작이 활성화됩니다.
- **Back to 2×2:** 네 화면 보기로 돌아갑니다.
- **Previous / Next:** 등록된 데스크톱을 네 개 단위로 넘깁니다. 확대 상태에서는 먼저 Back to 2×2를 누릅니다.
- **Refresh:** 등록 목록을 다시 읽습니다.

실제 조작 순서는 다음과 같습니다.

1. **#2 타일의 Focus & control**을 누릅니다. 상태가 **Control enabled**로 바뀌면 가상 데스크톱의 **Home**을 열어 파일 관리자를 조작합니다.

![두 번째 데스크톱을 확대하여 Home 파일 관리자를 연 화면](media/multiview/multiview-focus-control.png)

2. 오른쪽 위 **Back to 2×2**로 돌아갑니다. 같은 방법으로 #3에서 터미널을 열어 입력하고, #4에서 Firefox를 엽니다. 아래 화면에서는 #1의 Juice Shop, #2의 파일 관리자, #3의 터미널, #4의 Firefox가 각각 다른 상태로 유지됩니다.

![네 데스크톱에 각각 다른 앱을 열어 독립적인 입력을 확인한 화면](media/multiview/multiview-independent-input.png)

3. 아래쪽 **Next**를 눌러 `Page 2 of 2`로 이동합니다. #5가 **Connected**인지 확인하고 **Focus & control**을 누르면 이 화면도 직접 조작할 수 있습니다. 촬영에서는 #5 터미널 입력까지 확인했습니다. 네 화면 보기로 돌아온 뒤 **Previous**를 누르면 첫 페이지로 돌아갑니다.

![두 번째 페이지에서 다섯 번째 데스크톱이 연결된 화면과 Previous 버튼](media/multiview/multiview-second-page.png)

페이지를 바꿀 때 화면 밖의 VNC 미리보기 연결은 해제됩니다. 컨테이너나 이미 실행 중인 녹화·재생을 중지하는 동작은 아닙니다.

Windows에서 위의 연결·확대·독립 입력·페이지 전환을 확인했습니다. macOS는 자동 패키지 검사 통과까지 확인했으며, 위 스크린샷은 macOS GUI 검증 화면이 아닙니다.

### 상태 표시 읽기

타일의 번호는 등록 목록에서 대상을 구분하는 번호입니다. 녹화 번호나 동시에 실행 중인 작업 수가 아닙니다.

| 표시 | 의미 |
|---|---|
| `Connected` | VNC 화면 연결이 완료됨. 자동화 실행 중이라는 뜻은 아님 |
| `Control enabled` | 현재 확대해서 직접 조작할 수 있는 화면 |
| `Connecting` | VNC 연결 중 |
| `Password required` / `Needs credentials` | 해당 VNC의 인증 정보 필요 |
| `Authentication failed` | VNC 인증 실패 |
| `Disconnected` / `Unavailable` | 화면에 연결되지 않았거나 연결이 끊김 |

레코더의 제어 연결이 있는 경우에는 자동화 상태도 별도로 표시됩니다.

| 자동화 상태 | 의미 |
|---|---|
| `Idle` | 해당 레코더가 녹화·재생 중이 아님 |
| `Recording` | 입력 동작 녹화 중 |
| `Replaying` | 저장된 작업 재생 중 |
| `Replay paused` | 재생을 일시정지하고 개입을 기다리는 중 |
| `OCR needs intervention` | OCR 기대값 검증 실패 등으로 개입 요청이 전달됨 |

레코더 연결이 없는 타일에서는 자동화 상태를 추정해서 표시하지 않습니다. 단순히 화면이 연결됐다는 이유로 `Replaying`이라고 표시하지 않습니다.

선택한 타일에 레코더 제어가 연결되어 있으면 **Pause**, **Resume**, **Stop replay**가 상태에 맞게 나타납니다. **Open toolbar**는 해당 레코더의 noVNC 도구 화면을 엽니다. OCR 검증 실패에 대한 개입 요청은 앱 자체의 고장과 구분해서 확인하세요.

### 파일 위치

각 워크스페이스의 기본 파일 위치는 다음과 같습니다.

| 내용 | 워크스페이스 아래 경로 |
|---|---|
| 녹화 파일 | `recordings/날짜-시간/` |
| Podman CPU 가상 데스크톱 홈 | `sandbox/volumes/podman/cpu/home/` |
| 가상 데스크톱의 Downloads | `sandbox/volumes/podman/cpu/home/Downloads/` |
| Desktop 설정 | `config/desktop.json` |
| 멀티뷰 진단 로그 | 멀티뷰를 실행한 준비된 워크스페이스의 `config/multiview.log` |

환경 재사용 설정은 선택한 워크스페이스의 `config/desktop.json`에 `environment_workspace`로 저장됩니다. 그 설정이 있어도 `recordings`와 `sandbox`의 위치는 환경을 제공한 폴더로 바뀌지 않습니다.

## 3. noVNC 브라우저에서 워크플로 녹화

1. 사이드바에서 **Create Recording**을 선택합니다. 제목, 목적, 대상 앱, 실행 전 조건을 작성하고 사용할 컬렉션을 선택합니다. 새 그룹은 **Collections → Create Collection**에서 만듭니다.
2. 편집기의 **Start Recording**을 누르면 noVNC 웹 툴바가 열립니다. 한 번에 하나의 작업 단계를 녹화하고 창 배치를 유지하세요.
3. 계정 정보가 필요한 경우 대상 필드에 초점을 둔 상태에서 웹 툴바의 **Start Credential Input**을 선택합니다. 변수명을 정한 뒤 게스트 화면에 값을 입력하고, 다음 동작 전에 보호 입력을 끝냅니다. 녹화에는 값 대신 변수 참조가 저장됩니다.
4. **Drag OCR Region**으로 폼 라벨이나 로그인 후 표시되는 항목의 범위를 지정합니다. 텍스트가 보일 때 OCR 결과를 확인한 뒤 저장하세요. 앱이 화면 키보드를 쓰면 해당 영역과 재생 일시정지 조건을 지정할 수 있습니다.
5. VS Code 녹화 편집기로 돌아와 **Stop and Save**를 누릅니다. 저장 폴더에서 Python 재생, Robot 파일, `events.jsonl`, `meta.json`을 확인합니다. **Collections**는 Robot의 `Metadata    Title`과 `Metadata    Description`을 읽습니다.

<a id="recorder-studio"></a>

## 4. VS Code Recorder Studio

![Recorder Studio에서 실제 Podman 데스크톱을 확대하고 직접 조작하는 화면](media/recorder-studio-focus.jpg)

신뢰하는 로컬 VS Code 창에서 명령 팔레트의 **RPA Sandbox: Open Recorder Studio**를 실행하거나, **Sandboxes**의 실행 중인 에이전트 샌드박스에서 여세요. Integrated Browser와 워크스페이스 Python 환경의 noVNC가 필요합니다. Tkinter는 필요하지 않습니다. Integrated Browser가 없다면 **Create Recording**을 사용하세요.

1. **Focus**로 화면을 확대하거나 **Full Screen**을 누릅니다. 이 단계에서는 화면이 읽기 전용입니다.
2. **Take Over**로 입력을 시작합니다. 로컬 에이전트 샌드박스에서는 에이전트 입력도 차단됩니다. 일반 VNC 워크스페이스에서는 이 뷰어의 입력만 제어합니다. 전체 화면을 나가도 제어권은 유지되므로 **Return Control**로 명시적으로 반환합니다.
3. **Start Recording**으로 녹화합니다. 비밀값에는 **Protected Input**, OCR 확인 영역에는 **Screen Checkpoint**를 씁니다.
4. **Stop & Review**에서 초안을 확인하고, 필요하면 컬렉션을 선택한 뒤 **Save Workflow**를 누릅니다. 저장만으로 재생되지 않습니다. 화면을 녹화 시작 상태로 돌리고, 연결된 화면을 확대하고 조작할 수 있을 때 **Test Replay… → Open Replay Console**을 선택합니다. 링크를 열고 **Saved workflow → Run Workflow**로 재생하세요.

내장 Studio에는 **Files** 패널이 없습니다. [지원되는 관리형 데스크톱의 noVNC 브라우저 사이드바](toolbar.ko.md#rpa-exchange에서-파일-주고받기)에서 이용하세요. [구형 Tkinter 레코더 사용법](recorder-gui.ko.md)은 기존 작업을 위해 남겨 둡니다.

## 5. Robot과 MCP로 실행

**Run History** 메뉴에서 **Browse Robot Pipelines**로 실행 순서를 확인하고, 실행 기록을 펼쳐 단계별 성공·실패·건너뜀을 확인합니다. MCP는 VS Code 확장의 로컬 stdio 공급자나 MCPB를 지원하는 클라이언트에서 사용할 수 있습니다. 네트워크 서비스가 필요하면 [자체 호스팅 MCP 가이드](../vps/README.md)를 확인하세요. 같은 Python 환경과 녹화 폴더를 선택하세요.

Juice Shop 데모는 로그인 화면을 열고, OCR로 입력 필드를 확인한 다음, 실행 시 받은 이메일·비밀번호를 입력하고 **Enter**를 한 번 누릅니다. 마지막으로 **Account → Logout**이 보이는지 OCR로 검증합니다. 단계 목록과 입력 변수는 [예제 안내](../examples/juice-shop/README.md)에 있습니다.

- 반복 실행에 쓸 값은 **Set Workflow Input**에 저장한 뒤 MCP 연결을 다시 엽니다. 1회 실행에 쓸 값은 에이전트가 `runtime_values`로 전달할 수 있습니다. MCP 호스트가 일반 호출 인자를 기록할 수 있으므로 에이전트는 비밀번호를 그렇게 전달하기 전에 사용자 동의를 받습니다.
- 실패하면 단계 이름과 OCR 영역을 확인하고 실제 화면을 봅니다. 제출 동작이 완료됐더라도 로그인 상태가 확인될 때까지 재제출 여부를 결정하지 마세요.
- 수정이 필요하면 실패 단계를 검토하고 교체 녹화를 만든 뒤 MCP에서 승인합니다. 실제 화면 상태를 확인한 후 해당 단계부터 재개합니다. 작업이 연 창과 탭은 실행 결과를 확인한 뒤 닫을지 결정할 수 있습니다.

## Debian 13과 VirtualBox VNC 데모

[![Debian 13 VirtualBox 게스트의 Juice Shop 로그인 데모](media/juice-shop-demo.jpg)](media/juice-shop/juice-shop-demo.mp4)

[데모 영상 보기(MP4, 2분 38초)](media/juice-shop/juice-shop-demo.mp4) · [한국어 상세 가이드](guide.ko.md) · [English guide](guide.en.md)

VS Code와 MCP에서 저장된 Juice Shop 작업을 불러와 **VirtualBox VNC**로 연결된 **Debian 13 게스트**의 Firefox에서 재생했습니다. **0:40**쯤에는 입력 후 로그인 폼에 머무르는 기존 제출 문제가 보입니다. **2:00**쯤 게스트 바탕화면에서 다시 재생해 Firefox를 열고, **2:21**쯤 수정된 흐름이 비밀번호 필드에서 제출합니다. **2:30**쯤 **Account → Logout** 메뉴로 로그인 성공을 확인합니다. 공개용 영상에서는 계정 입력을 가리고 채팅 영역과 음성을 제외했습니다.

## AltoroJ 모의 은행 데모

에이전트가 은행 화면에서 계좌를 조회하고 이체 폼을 작성합니다. 검토를 마친 뒤 제출하면 OCR로 완료 문구를 읽고 출금·입금 거래 ID를 대조합니다. [실행 가이드](../examples/altoroj/README.ko.md) · [이체 영상](media/altoroj/altoroj-collection.mp4)
