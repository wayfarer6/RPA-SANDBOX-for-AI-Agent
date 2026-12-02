# Quick Start (한국어)

[데스크톱 첫 녹화](quick-start-desktop.ko.md) · [VS Code 첫 녹화](quick-start-vsix.ko.md) · [자체 호스팅 MCP](../vps/README.md)

## Windows

Tkinter(Tcl/Tk)는 별도 데스크톱 앱과 구형 Recorder GUI에만 필요합니다. VS Code Recorder Studio를 사용할 때는 필요하지 않습니다.

1. [Python 3.13 64비트](https://www.python.org/ftp/python/3.13.16/python-3.13.16-amd64.exe)를 pip와 함께 설치합니다. 위의 데스크톱 앱 또는 구형 레코더를 사용한다면 Tcl/Tk도 포함하세요.
2. [Microsoft Visual C++ x64 재배포 가능 패키지](https://aka.ms/vs/17/release/vc_redist.x64.exe)를 설치합니다. 설치 프로그램에서 권한 승인을 요청할 수 있습니다.
3. 사용할 제품에서 작업 폴더를 지정합니다.

| 제품 | 시작 방법 |
|---|---|
| 데스크탑 | MSI 설치 → 앱 실행 → Workspace 선택 → Set Up Environment |
| VSIX | VSIX 설치 → 작업 폴더 열기 → RPA Sandbox → Setup & Diagnostics → Create Python Environment |
| MCP | 번들 설정의 Python 실행 경로와 Workspace 절대 경로 지정 → MCP 연결 |

Windows 설정 코드는 Python 3.13을 자동 검색하고 작업 폴더의 `.venv/Scripts/python.exe`만 사용합니다. 다른 버전의 기존 `.venv`는 백업 후 다시 만듭니다. MCP는 `RPA_WORKSPACE`가 필요하며 설치 로그는 `config/python-setup.log`에 저장합니다. 데스크탑 로그는 `config/setup.log`입니다.

이전 릴리스 참고: desktop-v0.1.3 / VSIX 0.5.23 / MCP 0.1.26에는 자동 전환 기능이 없었습니다. 해당 버전에서는 앱을 닫고 기존 `.venv`를 백업한 다음 작업 폴더에서 `py -3.13 -m venv .venv`를 실행하고 다시 설정하세요.

## macOS

[Homebrew](https://brew.sh/)를 준비한 뒤 터미널에서 실행합니다. Tkinter가 필요한 경우 Python과 버전을 맞춥니다([Homebrew 안내](https://formulae.brew.sh/formula/python-tk@3.13)).

```sh
brew install python@3.13
xcode-select --install
# 별도 데스크톱 앱 또는 구형 Recorder GUI를 사용할 때만:
brew install python-tk@3.13
python3.13 -c "import tkinter; print(tkinter.TkVersion)"
```

Xcode Command Line Tools가 이미 설치되어 있다면 다시 설치할 필요가 없습니다. OCR은 Apple Vision을 사용합니다.

- **데스크탑:** DMG에서 앱을 Applications로 복사 → 실행 → Workspace 선택 → Set Up Environment.
- **VSIX:** 작업 폴더 열기 → Setup & Diagnostics → Select Python Interpreter에서 `python3.13` 선택 → Create Python Environment → Install Required Python Packages. 실행 경로는 `command -v python3.13`으로 확인합니다.
- **MCP:** 패키지를 설치한 `.venv/bin/python`과 recordings 폴더를 지정합니다. 컨테이너 제어에는 `RPA_WORKSPACE`도 지정합니다.

기존 릴리즈가 Homebrew Python을 찾지 못하면 다음 명령으로 실행합니다.

```sh
RPA_DESKTOP_PYTHON="$(brew --prefix python@3.13)/bin/python3.13" "/Applications/RPA Sandbox.app/Contents/MacOS/rpa-sandbox"
```

## Linux

Ubuntu / Debian / Linux Mint에서는 다음 패키지를 준비합니다.

```sh
sudo apt update
sudo apt install python3 python3-venv
# 별도 데스크톱 앱 또는 구형 Recorder GUI를 사용할 때만:
sudo apt install python3-tk
python3 -c "import tkinter; print(tkinter.TkVersion)"
chmod +x RPA-Sandbox-linux-x86_64.AppImage
./RPA-Sandbox-linux-x86_64.AppImage
```

- **데스크탑:** AppImage 실행 → Workspace 선택 → Set Up Environment.
- **VSIX:** 작업 폴더 열기 → Setup & Diagnostics → Create Python Environment → Install Required Python Packages.
- **MCP:** PaddleOCR/PaddlePaddle 등 필요한 패키지가 설치된 `.venv/bin/python`과 recordings 폴더를 지정합니다. 컨테이너 제어에는 `RPA_WORKSPACE`도 지정합니다.

OS 패키지 설치 후 앱과 Compose는 현재 사용자의 권한으로 실행합니다. Python 3.10–3.13 환경을 사용하세요.

## VNC 및 컨테이너 연결

기존 VNC 대상은 Host·Port·Password를 지정하고 연결을 확인합니다. 예: `127.0.0.1:5901`. localhost는 앱/MCP가 실행되는 컴퓨터를 가리킵니다.

컨테이너를 사용하려면 Docker 또는 Podman 엔진과 Compose를 준비한 뒤, 데스크탑의 Sandbox Setup 또는 VS Code Welcome의 Start Workspace Container를 선택합니다. MCP에서는 `rpa_sandbox_start`를 호출합니다. 컨테이너는 Ubuntu GUI 환경이며, 외부 Windows 화면은 해당 VNC 서버 또는 하이퍼바이저의 VNC에 연결합니다.
