# RPA Recorder for OpenBot

[Download the recorder ZIP](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/latest/download/RPA-Recorder-OpenBot.zip)

## “내가 만들께”로 녹화하기

1. OpenBot을 실행하는 컴퓨터에 Python 3.12와 기본 브라우저를 준비하세요. 개인 VNC 작업 화면을 시작하세요. ZIP을 고정된 폴더에 풀고 폴더 안에서 Windows는 `py -3 install.py`, Mac과 Linux는 `python3 install.py`를 실행하세요. 설치 과정에서 웹 레코더용 라이브러리를 내려받습니다.
2. OpenBot에서 **Add a custom ACP agent**를 선택하세요. 이름은 **RPA Recorder**, ID는 `rpa-recorder`로 지정하고 설치 결과의 **Command**와 **Arguments**를 각각 붙여 넣으세요. 명령 경로는 따옴표 없이, 인수 경로는 따옴표와 함께 입력합니다.
3. 기본 대상은 `127.0.0.1:5900`입니다. 다른 개인 VNC 화면을 쓰면 환경 변수에 `RPA_VNC_HOST`와 `RPA_VNC_PORT`를 설정하세요. **Check agent → Save**를 누르고 새 에이전트의 제공자로 해당 ACP를 선택하세요.
4. 그 대화에 **내가 만들께** 또는 **내가 직접 만들게**를 입력하세요. 브라우저가 열리면 그 안에서 웹페이지나 프로그램의 버튼을 누르고 입력하는 과정을 보여 주세요. RPA가 그 순서를 저장해 다음에 그대로 따라 합니다. 비밀번호는 일반 키 입력으로 녹화하지 마세요.
5. 같은 대화에서 **녹화 중지**라고 보내세요. 화면에서 이미 중지했어도 같은 명령으로 정리할 수 있습니다. 저장된 단계를 검토하세요. 자동 재생은 하지 않습니다.

이 에이전트는 녹화 전용입니다. 별도 AI 모델, 계정 키, 프록시 없이 작동합니다. 일반 MCP 앱을 연결한 다른 대화에는 명령을 가로채는 기능이 없습니다. 에이전트를 실행하는 컴퓨터에서 브라우저가 열리며, 채팅을 보는 휴대폰에서 열리지는 않습니다. 신뢰하는 사용자만 접근 가능한 개인 작업 화면에만 연결하세요. 격리된 다중 사용자 환경에서는 Recorder Studio의 Take Control을 사용하세요.

## Setup in English

Extract the full archive on the graphical OpenBot host. Use Python 3.12 with venv and run `python3 install.py` (Windows: `py -3 install.py`). Keep the folder in place. Add a custom ACP agent in OpenBot. Copy the printed command and quoted argument into separate fields. Set the personal VNC host and port if needed, check the agent, save it and select it for your recorder chat. Use **Start recording** and **Stop recording** in that same chat. Only the VNC view is recorded. Protect passwords. No automatic replay.

This dedicated local agent starts the included personal recorder with your OS permissions. It does not use an AI model or a separate MCP connection. Never share it with untrusted users or connect it to a private agent sandbox. The default recording library is `~/.local/share/rpa-sandbox/recordings`. Override it with an absolute `RPA_RECORDINGS_DIR`. Disconnect the agent before removing its installation folder. Your recording library is separate.
