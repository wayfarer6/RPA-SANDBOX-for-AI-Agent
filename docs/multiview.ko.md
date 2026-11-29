# 여러 가상 데스크톱을 2×2로 보기

RPA Sandbox의 Multi-View는 등록된 VNC 데스크톱을 한 페이지에 최대 네 개씩 보여 줍니다. 화면을 클릭하면 해당 데스크톱을 크게 보고 조작할 수 있습니다. 다섯 개 이상 등록하면 **Previous / Next**로 다음 네 화면을 볼 수 있습니다.

멀티뷰를 여는 것만으로 컨테이너가 새로 만들어지지는 않습니다. 각 워크스페이스에 연결할 가상 데스크톱을 먼저 시작하세요. 서로 다른 화면 네 개를 보려면 네 워크스페이스의 VNC 대상도 서로 달라야 합니다.

## Desktop 앱

1. **1 Environment → Workspace folder → Browse…**에서 사용할 워크스페이스 폴더를 선택합니다. 선택한 폴더는 등록 목록에 남습니다.
2. 처음 사용하는 환경이라면 **Set Up Environment**를 실행합니다. 이미 준비된 환경을 재사용하는 방법은 아래를 참고하세요.
3. **5 View Sandbox**를 엽니다.
4. **Active Desktop**에서 원하는 워크스페이스를 선택합니다. 목록에는 `#번호 이름 · 호스트:포트 (상태)`가 표시됩니다.
5. **Container engine**과 **Graphics**를 선택한 뒤 **Start Sandbox**를 누릅니다. 기존과 같이 Ubuntu 24.04 XFCE 데스크톱을 준비합니다.
6. **Open Web UI (noVNC)**는 선택한 워크스페이스의 개별 화면을 엽니다. **Open 2x2 Multi-View**는 등록된 데스크톱들을 모아 보여 줍니다.

워크스페이스를 전환해도 다른 워크스페이스의 레코더 창은 유지됩니다. **Stop**은 현재 선택한 워크스페이스의 컨테이너를 중지합니다. 다른 화면을 중지하려면 먼저 Active Desktop에서 대상을 확인하세요.

### Python과 OCR 환경을 다시 설치하지 않고 네 화면 준비하기

첫 번째 워크스페이스에서 환경 준비를 완료했다면 나머지 워크스페이스는 같은 Python 및 OCR 환경을 사용할 수 있습니다.

예를 들어 첫 번째 폴더가 `C:\Users\USER\RPA-Sandbox`라면 다음과 같이 진행합니다.

1. **1 Environment → Workspace folder → Browse…**에서 두 번째 폴더를 선택하거나 만듭니다. 예: `C:\Users\USER\RPA-Sandbox-2`.
2. **Reuse Ready Environment…**를 누르고 이미 **Ready**인 첫 번째 워크스페이스 `C:\Users\USER\RPA-Sandbox`를 선택합니다.
3. 공유 환경이 Ready로 표시되는지 확인합니다. Python 패키지와 OCR 모델을 다시 설치할 필요가 없습니다.
4. **5 View Sandbox → Podman Desktop → CPU → Start Sandbox**를 누릅니다.
5. 세 번째와 네 번째 폴더도 같은 순서로 준비합니다.
6. **Open 2x2 Multi-View**를 누릅니다.

공유하는 것은 Python 실행 환경과 OCR 모델입니다. 각 워크스페이스의 녹화, 컨테이너, 가상 데스크톱 파일은 독립적으로 유지됩니다. 환경을 제공하는 첫 번째 폴더의 `.venv`를 삭제하거나 이동하면 이를 사용하는 워크스페이스에서도 환경을 사용할 수 없게 됩니다.

컨테이너마다 CPU와 메모리는 별도로 사용합니다. 환경 재사용은 설치와 모델 다운로드를 줄이는 기능이며, 네 컨테이너의 메모리를 하나로 합치는 기능은 아닙니다.

## VS Code 확장 프로그램

1. VS Code에서 사용할 폴더들을 워크스페이스에 추가합니다. **RPA Sandbox → Workspace Connections → Add workspace folder**에서도 추가할 수 있습니다.
2. 각 폴더의 Python 환경과 VNC 대상을 준비합니다. 컨테이너를 쓴다면 해당 워크스페이스의 **Start container**를 실행합니다.
3. RPA Sandbox 사이드바의 **Setup → Open 2x2 Multi-View**를 누릅니다. Setup 제목 표시줄의 멀티뷰 버튼이나 **Workspace Connections**의 같은 버튼도 사용할 수 있습니다.
4. 명령 팔레트에서는 **RPA Sandbox: Open 2x2 Multi-View**를 실행합니다.
5. **Workspace Connections**의 각 카드에 있는 **Open Web UI**는 해당 화면에 초점을 맞춘 멀티뷰를 엽니다.

Desktop 앱의 등록 목록과 VS Code에서 연 폴더 목록은 각각의 진입점에서 사용합니다. VS Code에서는 필요한 폴더를 워크스페이스에 추가했는지 확인하세요.

## 화면 조작과 다음 페이지

- **2×2 보기:** 네 화면은 보기 전용입니다. 미리보기 위에서 클릭해도 대상 앱에 클릭이 바로 전달되지 않습니다.
- **Focus & control / 화면 클릭:** 선택한 화면이 크게 표시되고 마우스·키보드 조작이 활성화됩니다.
- **Back to 2×2:** 네 화면 보기로 돌아갑니다.
- **Previous / Next:** 등록된 데스크톱을 네 개 단위로 넘깁니다. 확대 상태에서는 먼저 Back to 2×2를 누릅니다.
- **Refresh:** 등록 목록을 다시 읽습니다.

페이지를 바꿀 때 화면 밖의 VNC 미리보기 연결은 해제됩니다. 컨테이너나 이미 실행 중인 녹화·재생을 중지하는 동작은 아닙니다.

## 상태 표시 읽기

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

## 파일 위치

각 워크스페이스의 기본 파일 위치는 다음과 같습니다.

| 내용 | 워크스페이스 아래 경로 |
|---|---|
| 녹화 파일 | `recordings/날짜-시간/` |
| Podman CPU 가상 데스크톱 홈 | `sandbox/volumes/podman/cpu/home/` |
| 가상 데스크톱의 Downloads | `sandbox/volumes/podman/cpu/home/Downloads/` |
| Desktop 설정 | `config/desktop.json` |
| 멀티뷰 진단 로그 | 멀티뷰를 실행한 준비된 워크스페이스의 `config/multiview.log` |

환경 재사용 설정은 선택한 워크스페이스의 `config/desktop.json`에 `environment_workspace`로 저장됩니다. 그 설정이 있어도 `recordings`와 `sandbox`의 위치는 환경을 제공한 폴더로 바뀌지 않습니다.
