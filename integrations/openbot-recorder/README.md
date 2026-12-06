# RPA Recorder for OpenBot

[Download the recorder ZIP](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/latest/download/RPA-Recorder-OpenBot.zip)

## “내가 만들께”로 녹화하기

1. OpenBot을 실행하는 컴퓨터에 Python 3.13 64비트(Windows) 또는 Python 3.12~3.13(macOS·Linux)과 기본 브라우저를 준비하세요. 개인 VNC 작업 화면을 시작하세요. ZIP을 고정된 폴더에 풀고 폴더 안에서 Windows는 `py -3.13 install.py`, Mac과 Linux는 `python3 install.py`를 실행하세요. 설치 과정에서 웹 레코더용 라이브러리를 내려받습니다.
2. OpenBot에서 **Add a custom ACP agent**를 선택하세요. 이름은 **RPA Recorder**, ID는 `rpa-recorder`로 지정하고 설치 결과의 **Command**와 **Arguments**를 각각 붙여 넣으세요. 명령 경로는 따옴표 없이, 인수 경로는 따옴표와 함께 입력합니다.
3. 기본 대상은 `127.0.0.1:5900`입니다. 다른 개인 VNC 화면을 쓰면 환경 변수에 `RPA_VNC_HOST`와 `RPA_VNC_PORT`를 설정하세요. **Check agent → Save**를 누르고 새 에이전트의 제공자로 해당 ACP를 선택하세요.
4. 그 대화에 **내가 만들께** 또는 **내가 직접 만들게**를 입력하세요. 브라우저가 열리면 그 안에서 웹페이지나 프로그램의 버튼을 누르고 입력하는 과정을 보여 주세요. RPA가 그 순서를 저장해 다음에 그대로 따라 합니다. 비밀번호는 일반 키 입력으로 녹화하지 마세요.
5. 같은 대화에서 **녹화 중지**라고 보내세요. 화면에서 이미 중지했어도 같은 명령으로 정리할 수 있습니다. 저장된 단계를 검토하세요. 자동 재생은 하지 않습니다.

이 에이전트는 녹화 전용입니다. 별도 AI 모델, 계정 키, 프록시 없이 작동합니다. 일반 MCP 앱을 연결한 다른 대화에는 명령을 가로채는 기능이 없습니다. 에이전트를 실행하는 컴퓨터에서 브라우저가 열리며, 채팅을 보는 휴대폰에서 열리지는 않습니다. 신뢰하는 사용자만 접근 가능한 개인 작업 화면에만 연결하세요. 격리된 다중 사용자 환경에서는 Recorder Studio의 Take Control을 사용하세요.

## Setup in English

Extract the full archive on the graphical OpenBot host. Use 64-bit Python 3.13 on Windows or Python 3.12–3.13 with venv on macOS and Linux and run `python3 install.py` (Windows: `py -3.13 install.py`). Keep the folder in place. Add a custom ACP agent in OpenBot. Copy the printed command and quoted argument into separate fields. Set the personal VNC host and port if needed, check the agent, save it and select it for your recorder chat. Use **Start recording** and **Stop recording** in that same chat. Only the VNC view is recorded. Protect passwords. No automatic replay.

This dedicated local agent starts the included personal recorder with your OS permissions. It does not use an AI model or a separate MCP connection. Never share it with untrusted users or connect it to a private agent sandbox. The default recording library is `~/.local/share/rpa-sandbox/recordings`. Override it with an absolute `RPA_RECORDINGS_DIR`. Disconnect the agent before removing its installation folder. Your recording library is separate.

## 연결이 안 될 때 · Troubleshooting

| 증상 · Symptom | 확인할 항목 · Check |
| --- | --- |
| 문구를 설명만 함 · Only describes the command | 전용 ACP 에이전트를 선택하고 따옴표 없이 명령만 보내세요. Select the dedicated agent and send the command alone. |
| 창이 보이지 않음 · No browser window | OpenBot 호스트의 그래픽 로그인과 기본 브라우저를 확인하세요. Check the graphical session and default browser on the host. |
| VNC 연결 실패 · VNC unavailable | 개인 VNC 서버를 시작하고 실제 포트를 확인하세요. Start the personal VNC desktop and verify the published port. |
| 이전 세션이 남음 · Already recording | 시작한 대화에서 “녹화 중지”를 보내세요. Send “Stop recording” in the original chat. |

Windows에서는 첫 연결 시 작업 폴더의 Python 환경을 준비합니다. 런타임 DLL 오류가 나면 [Visual C++ x64 재배포 패키지](https://aka.ms/vs/17/release/vc_redist.x64.exe)를 설치하세요. Windows prepares a workspace environment on first use. Install the linked runtime if DLLs are missing.
