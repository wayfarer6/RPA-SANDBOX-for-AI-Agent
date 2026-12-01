# RPA Sandbox 데스크톱 앱


Windows 환경 설정은 **Python 3.13 (64비트)**을 자동 검색하고 작업 폴더의 `.venv` 인터프리터만 사용합니다. 기존 `.venv`가 다른 버전이면 백업 후 다시 만듭니다. [Python 설치 파일(.exe)](https://www.python.org/ftp/python/3.13.16/python-3.13.16-amd64.exe)을 받아 pip와 Tcl/Tk를 포함하여 설치하세요. VS Code에서는 **Setup → Create Python Environment**를 누릅니다. Windows에서는 전역 Python을 작업 인터프리터로 지정하지 않습니다.

[VSIX Welcome에서 workspace 컨테이너 시작하기](sandbox/workspace.ko.md)
[English](desktop-app.en.md) · [레코더 GUI](recorder-gui.ko.md) · [noVNC RPA Toolbar](toolbar.ko.md)

데스크톱 앱은 작업 폴더, 녹화 컬렉션, VNC 대상, 로컬 MCP 서버를 한 창에서 설정합니다. **Open Web UI**를 누르면 브라우저에 VNC 게스트 화면과 RPA Toolbar가 함께 열립니다. 아래 화면은 Linux AppImage `desktop-v0.1.2`에서 캡처했습니다.

![Environment, Recordings, Collections, MCP Server, View Sandbox 탭이 있는 RPA Sandbox Welcome 창 전체](media/desktop-welcome.png)

## 설치와 첫 실행

[데스크톱 앱 릴리스](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/tag/desktop-v0.1.5)에서 운영체제에 맞는 MSI, AppImage, DMG를 받습니다. Linux에서는 Tkinter와 venv를 사용할 수 있는 Python을 설치한 뒤 AppImage를 실행합니다.

```sh
chmod +x RPA-Sandbox-linux-x86_64.AppImage
./RPA-Sandbox-linux-x86_64.AppImage
```

1. **Environment**에서 작업 폴더를 고르고 **Set Up Environment**를 누릅니다. 앱은 해당 폴더의 `.venv`에 Python 패키지를 설치하고 OCR을 준비합니다. Ubuntu GUI 컨테이너를 함께 준비하려면 체크박스를 선택합니다.
2. **Recordings**에서 녹화 폴더와 VNC 호스트·포트를 입력하고 **Save Settings**를 누릅니다. VNC 비밀번호는 현재 앱 세션에만 입력합니다. **Open Recorder GUI**는 Tkinter 레코더를, **Open Web UI**는 브라우저 화면을 엽니다.
3. **Workflows**에서 컬렉션 ZIP을 가져오거나 내보냅니다. 아래 화면은 동봉된 Juice Shop 컬렉션의 녹화 8개를 가져온 상태입니다.
4. **Agent Connection**에서 **Start Server**를 누른 뒤 **Copy Codex Configuration** 또는 **Copy MCP Client JSON**으로 연결 설정을 복사합니다. 앱이 열려 있고 서버가 켜져 있어야 MCP 클라이언트가 연결됩니다.
5. **View Sandbox**에서 Docker 또는 Podman과 CPU·GPU 방식을 선택해 Ubuntu XFCE VNC 데스크톱을 시작하거나 중지할 수 있습니다. 외부 VM의 VNC 서버를 쓰는 경우에는 Recordings 탭에 그 접속점을 입력합니다.

![Welcome 창의 Collections 탭에 Juice Shop 녹화 8개가 표시된 모습](media/desktop-collections.png)

## 전체 noVNC 화면과 사이드바

**Open Web UI**를 누르면 왼쪽에 VNC 게스트 화면, 오른쪽에 **RPA Toolbar**가 보입니다. 아래 화면에서는 게스트 Firefox가 Juice Shop의 Orange 검색 결과를 보여 주고, 사이드바에는 `Juice Shop | Search Orange` 녹화가 선택돼 있습니다.

![브라우저 전체 창: 왼쪽의 Juice Shop VNC 화면과 오른쪽 RPA Toolbar의 재생 스크립트·입력 변수·메타데이터](media/desktop-novnc-full.png)

- **Screen**으로 게스트 화면을 연결합니다. 화면에서 클릭하거나 입력한 동작을 녹화할 수 있습니다.
- **Replay Script (.py)**에서 녹화를 고르고 필요한 실행 입력을 채운 뒤 **Replay Selected .py**를 누릅니다. 실행 중에는 Pause·Resume·Stop으로 상태를 제어합니다.
- **Script Info & Index**에서 제목, 설명, 대상 앱, 시작 조건을 확인하고 메타데이터를 저장합니다.
- 녹화할 때는 자격 증명을 변수로 지정하고 OCR 영역을 추가해 재생 결과를 검증합니다. 자세한 조작은 [noVNC RPA Toolbar 안내](toolbar.ko.md)에 있습니다.

## 예제 컬렉션을 VNC로 재생하기

동봉된 `juice-shop.zip`을 **Collections → Import ZIP**으로 가져옵니다. VNC 게스트의 화면을 **1920×1080, 배율 100%**로 맞추고 Juice Shop에 접근할 수 있게 합니다. 예제의 URL 입력에는 호스트가 아니라 **VNC 게스트에서 접속 가능한 주소**를 사용합니다.

이번 Linux 검수에서는 AppImage에 포함된 MCP 서버로 **Dismiss welcome dialog**, **Search Apple**, **Search Orange**를 순서대로 실행했습니다. 세 단계 모두 종료 코드 0이었고, 게스트 화면에서 검색 결과와 OCR 확인을 검증했습니다. 로그인·가입 예제에는 별도의 실행 입력과 계정 정보가 필요합니다.

## VNC 샌드박스 연결

앱은 VNC 접속점을 통해 화면을 읽고 포인터·키 입력을 보냅니다. 따라서 VNC를 제공하는 하이퍼바이저의 Windows, Linux, macOS 게스트를 작업용 샌드박스로 연결할 수 있습니다. 녹화와 재생에는 대상 화면의 해상도와 배치가 맞아야 합니다. 연결 구조는 [README 다이어그램](../README.ko.md#vnc-가상-머신을-샌드박스로-사용)을 참고하세요.
