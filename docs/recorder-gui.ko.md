# Tkinter Recorder GUI 사용법

[English](recorder-gui.en.md) · [noVNC RPA Toolbar](toolbar.ko.md)

Tkinter 창에서는 VNC 대상과 녹화 폴더를 정하고, 녹화를 시작하거나 기존 Python 스크립트를 재생합니다. **Connect Screen**을 누르면 브라우저에 실제 게스트 화면과 RPA Toolbar가 열립니다.

> 새 워크플로는 [VS Code Recorder Studio](guide.ko.md#recorder-studio)에서 녹화하는 것을 권장합니다. 이 문서는 기존 Tkinter 레코더용입니다.

## 창 열기

VS Code의 **RPA Sandbox → Recorder GUI**를 선택합니다. 터미널에서는 Tkinter를 지원하는 Python과 [프로젝트 의존성](guide.ko.md)을 설치한 후, 저장소 루트에서 아래처럼 실행합니다. 이 명령은 로컬 AltoroJ 실습의 녹화 폴더와 VNC 포트를 사용합니다. 자신의 VM을 쓰려면 폴더와 포트를 바꾸세요.

```sh
.venv/bin/python sample-rpa/gui_recorder-v7.py --gui \
  --base-dir examples/altoroj --host 127.0.0.1 --port 5905
```

1. **Target VNC Server**에서 **Host**, **Port**, **Password**에 VNC 서버 접속 정보를 넣습니다. 게스트 해상도 1920×1080, 배율 100%에서 **Scale**은 `1.0`으로 둡니다. **Connect Screen**으로 게스트가 맞는지 확인합니다.
2. 새 작업을 녹화하려면 **Title**, **Target App**, **Description**, **Preconditions**를 작성하고 **Start Recording**을 누릅니다. 브라우저에 열린 게스트에서 작업하고, 계정 입력 변수나 OCR 성공 조건은 [RPA Toolbar](toolbar.ko.md)에서 추가합니다. **Stop Recording**을 누르면 이벤트가 있는 녹화가 저장되고 생성한 스크립트가 선택됩니다.
3. 기존 작업을 실행하려면 **Replay Script (.py)** 목록에서 고르거나 **Browse .py...**로 파일을 엽니다. **Script Variables**에 이번 실행 값을 넣고 게스트를 시작 조건에 맞춥니다. **Open Screen on Replay**를 켜고 **Replay Selected**를 누르면 실행을 보면서 확인할 수 있습니다.
4. **Logs**에서 저장 경로, 실행 결과, 오류를 확인합니다. **Open Folder**로 녹화를 찾아 Python 파일과 같은 이름의 Robot 파일을 확인합니다. 다른 에이전트에게 넘기기 전, 다른 입력값으로 한 번 더 실행해 같은 성공 조건을 통과하는지 확인하세요.

**Speed**는 녹화 이벤트 재생 속도, **OCR Retries**는 OCR 확인 실패 후 재시도 횟수를 조정합니다. **Warmup OCR**은 선택한 환경의 OCR 엔진을 미리 준비합니다. 이름이나 시작 조건을 수정한 뒤에는 **Save Metadata**, 스크립트 목록을 파일로 내보낼 때는 **Export Index**를 사용합니다.
