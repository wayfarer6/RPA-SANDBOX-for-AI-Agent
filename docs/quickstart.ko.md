# 설치 경로 선택하기

[English](quickstart.en.md) · [문서 목차](README.md) · [자체 호스팅](../vps/README.ko.md)

## 무엇을 내려받아야 하나요?

| 목적 | 설치 파일 | 첫 단계 |
| --- | --- | --- |
| 앱에서 직접 녹화하고 재생 | [Desktop 0.1.19](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/tag/desktop-v0.1.19) | [데스크톱 첫 녹화](quick-start-desktop.ko.md) |
| VS Code 안에서 녹화하고 단계 검토 | [VSIX 0.5.46](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/download/v0.5.46/rpa-sandbox.vsix) | [VS Code 첫 녹화](quick-start-vsix.ko.md) |
| OpenBot에서 “내가 만들께”로 녹화 시작 | [RPA Recorder ZIP](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/download/v0.5.46/RPA-Recorder-OpenBot.zip) | [전용 ACP 에이전트 설정](../integrations/openbot-recorder/README.md) |
| AI가 저장된 작업을 찾고 실행 | [MCPB 0.1.48](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/download/v0.5.46/rpa-sandbox.mcpb) | MCPB 지원 앱에 설치하거나 [OpenBot 로컬 MCP](integrations/openbot/README.md) 연결 |

첫 녹화에는 한 가지 경로만 선택하세요. 일반 AI 대화에서는 모델이 녹화 도구를 호출해야 합니다. 전용 녹화 에이전트는 명령을 직접 처리합니다.

## Windows

- **데스크톱** — x64 MSI에 Python이 포함됩니다. 설치 후 **Sandboxes**를 열고 작업 화면을 선택하세요. 구형 앱에서 쓰던 녹화 폴더는 **Settings & Diagnostics → Open Recordings Folder…**에서 연결합니다.
- **VS Code와 개인 MCP** — Python 3.13 64비트와 pip를 설치하세요. 런타임 DLL이 없다는 메시지가 표시되면 [Visual C++ x64 재배포 패키지](https://aka.ms/vs/17/release/vc_redist.x64.exe)를 설치합니다. MCP에는 절대 경로로 작업 폴더를 지정하세요. 첫 실행 시 작업 폴더의 Python 가상 환경을 준비합니다.
- **OpenBot 녹화 전용** — ZIP 전체를 고정된 폴더에 풀고 그 안에서 `py -3.13 install.py`를 실행하세요. 출력된 두 경로를 **Add a custom ACP agent**의 Command와 Arguments에 각각 입력합니다.

## macOS

데스크톱 앱은 DMG에서 응용 프로그램 폴더로 복사합니다. Homebrew로 Python을 준비한다면 아래 명령을 사용하세요. Tk는 macOS 데스크톱 앱과 구형 GUI에만 필요합니다.

```sh
brew install python@3.13
command -v python3.13
# macOS 데스크톱 앱 또는 구형 GUI
brew install python-tk@3.13
python3.13 -c "import tkinter; print(tkinter.TkVersion)"
```

Apple Vision OCR을 사용하려면 Xcode 명령줄 도구가 필요합니다. 설치되지 않았다면 `xcode-select --install`을 실행하세요. VS Code에서는 **Select Python Interpreter**로 위에서 확인한 Python을 선택합니다.

## Linux

x86_64 데스크톱 앱은 파일을 내려받은 폴더에서 실행합니다. Python과 Tk를 따로 설치할 필요가 없습니다.

```sh
chmod +x RPA-Sandbox-linux-x86_64.AppImage
./RPA-Sandbox-linux-x86_64.AppImage
```

Ubuntu·Debian 계열에서 VS Code나 Python 기반 에이전트를 쓸 때는 `sudo apt install python3 python3-venv`로 준비하세요. 구형 GUI에만 `python3-tk`가 필요합니다. 앱과 Compose는 일반 사용자로 실행하세요.

## 연결 확인

1. 이미 VNC 화면이 있다면 호스트, 포트와 인증 정보를 확인합니다. `127.0.0.1`은 앱 또는 에이전트가 실행되는 컴퓨터입니다. 화면이 없다면 Docker 또는 Podman과 Compose를 준비하고 데스크톱 앱에서 **Start Sandbox…** 또는 VS Code에서 **Start Workspace Container**를 실행하세요.
2. 녹화할 화면을 **1920 × 1080**, 게스트 배율 **100%**, 레코더 배율 **1.0**으로 맞춥니다. 빈 편집기에 테스트 문장만 입력하세요. 비밀번호는 일반 키 입력으로 남기지 마세요.
3. 녹화를 중지하고 저장한 단계를 검토하세요. MCP 연결만 확인할 때는 `rpa_list_workflows`를 호출하세요. 새 폴더라면 빈 목록이 정상입니다. 재생은 별도로 승인한 뒤 실행하세요.
