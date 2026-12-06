# Workspace 컨테이너 샌드박스

[English](workspace.en.md) · [데스크톱 앱](../desktop-app.ko.md) · [사용 가이드](../guide.ko.md)

VSIX Welcome에서 workspace를 선택하고 Docker 또는 Podman으로 Ubuntu XFCE 데스크톱을 시작합니다. 데스크톱 앱, VSIX, MCP는 같은 workspace의 컨테이너 설정을 사용합니다. 1920×1080 Ubuntu XFCE 화면이 준비되면 VNC 주소가 자동으로 연결됩니다.

![이전 VS Code Welcome 화면에 표시된 Docker 시작 결과](../media/vscode/vscode-sandbox-docker.png)

## 준비

- VS Code에서 사용할 workspace를 엽니다. **Create Python Environment** 또는 **Select Python Interpreter**로 Python을 준비합니다.
- Docker와 Docker Compose, 또는 Podman과 Compose provider를 설치하고 엔진을 실행합니다.
- Windows에서는 Docker Desktop의 WSL 2 기반 **Linux 컨테이너** 환경을 사용합니다. Windows 호스트에서도 샌드박스 내부는 Ubuntu Linux입니다.
- 현재 사용자 계정에서 엔진을 사용할 수 있으면 VS Code나 RPA Sandbox를 관리자 권한으로 실행할 필요가 없습니다. 앱은 현재 사용자의 `docker compose` 또는 `podman compose`를 호출하며 권한 상승을 요청하지 않습니다. 엔진과 WSL의 최초 설치·설정은 별도로 준비합니다. [Docker의 Windows 권한 안내](https://docs.docker.com/desktop/setup/install/windows-permission-requirements/)

## Welcome에서 시작하기

1. **RPA Sandbox → How to Use**로 Welcome을 엽니다.
2. **Start a workspace sandbox container** 단계를 선택합니다.
3. **Start Workspace Container**를 누르고 `docker` 또는 `podman`을 고릅니다. 여러 workspace가 열려 있으면 사용할 폴더를 선택합니다.
4. 첫 실행에서는 이미지를 빌드합니다. **RPA Sandbox Containers** 출력과 workspace의 `sandbox/` 로그에서 진행 상황을 확인합니다.
5. 준비 완료 알림이 나타나면 **Open Web Console / Replay**로 VNC 화면을 엽니다. 녹화 폴더를 선택하고 컬렉션의 작업을 재생할 수 있습니다.
6. **Workspace Container Status**로 상태를 조회하고, **Stop Workspace Container**로 중지합니다. 다시 시작해도 게스트 홈 파일은 유지됩니다.

![이전 VS Code 화면에 표시된 Docker 컨테이너 실행 상태](../media/vscode/vscode-sandbox-status.png)

## Workspace에 저장되는 것

| 위치 | 내용 |
| --- | --- |
| `config/sandbox.json` | 엔진, 그래픽 모드, 실행 상태와 VNC 주소 |
| `config/desktop.json` | 데스크톱 앱의 연결 설정 |
| `.vscode/settings.json` | VSIX에서 시작한 컨테이너의 VNC 호스트·포트 |
| `sandbox/` | Compose 구성, 빌드 레시피와 엔진별 로그 |
| `sandbox/volumes/<engine>/<mode>/home/` | 재시작 후에도 유지되는 게스트 홈 |

VSIX의 시작 버튼은 CPU 모드를 사용합니다. 데스크톱 앱과 MCP에서는 환경에 맞는 Mesa 또는 NVIDIA 모드도 선택할 수 있습니다. 엔진이나 그래픽 모드를 바꾸려면 실행 중인 컨테이너를 먼저 중지합니다.

## MCP에서 제어하기

MCP 호스트에 `RPA_WORKSPACE`를 workspace의 절대 경로로 지정합니다. 기존 녹화 조회·재생에는 `RPA_RECORDINGS_DIR`도 설정합니다.

| 도구 | 동작 |
| --- | --- |
| `rpa_sandbox_status` | 현재 workspace의 컨테이너 상태 조회 |
| `rpa_sandbox_start` | 컨테이너 생성 또는 시작, VNC 대상 자동 연결 |
| `rpa_sandbox_stop` | 게스트 홈을 보존하며 컨테이너 중지 |

시작 인수 예: `{"engine":"docker","mode":"cpu"}`. 이후 `rpa_read_screen`으로 화면을 읽거나 저장된 워크플로를 재생합니다. 이 기능의 생성·시작·중지 대상은 컨테이너입니다.
