# noVNC RPA Toolbar 사용법

[English](toolbar.en.md) · [VS Code Recorder Studio](guide.ko.md#recorder-studio) · [구형 Tkinter Recorder GUI](recorder-gui.ko.md)

브라우저 왼쪽의 게스트 화면에서 실제 작업을 하고, 오른쪽 **RPA Toolbar**에서 녹화 변수와 검증 조건을 지정합니다. 먼저 [설정 가이드](guide.ko.md)에 따라 VNC 대상을 연결합니다. 좌표 녹화에는 게스트 해상도 1920×1080, 화면 배율 100%, 레코더 Scale 1.0을 사용합니다.

![AltoroJ 로그인을 선택한 도구 모음. 위에서부터 화면 연결, 스크립트 선택, 입력 변수, 재생, 메타데이터가 보입니다.](media/recorder/rpa-toolbar.png)

## 로그인 한 번을 녹화하기

1. VS Code의 **RPA Sandbox → Create Recording**에서 제목, 대상 앱, 시작 조건을 적고 녹화를 시작합니다. Tkinter에서는 **Start Recording**으로 시작합니다. 열린 브라우저에서 게스트 화면이 비어 있으면 **Connect Screen** 또는 **Screen**을 누릅니다.
2. 게스트에서 로그인 페이지를 열고 아이디 칸을 클릭합니다. 사이드바의 **Sensitive Credential**에서 유형과 변수 이름(예: `LOGIN_ID`)을 정하고 **Start Credential Input**을 누릅니다. 게스트 입력란에 값을 입력한 뒤 **End Credential Input**을 누릅니다. 비밀번호 칸에서도 별도 변수로 반복합니다. 이 구간은 입력한 키 대신 변수 연결을 기록합니다.
3. 게스트의 로그인 버튼을 클릭합니다. 성공한 사용자에게만 보이는 문구가 뜨면 **OCR Region Check → Drag OCR Region**으로 해당 영역을 드래그합니다. **Read**로 인식 결과를 보고 **Plain Text**에 기대 문구를 지정합니다. **Test Now**로 실제 화면을 검증하고 **Save**로 변경 사항을 저장합니다. 사용자별 기대값에는 **Masked Variable**을 사용할 수 있습니다.
4. **Stop Rec**로 저장합니다. **Saved workflow** 목록에서 녹화를 선택하고 시작 화면으로 돌아갑니다. 실행 변수에 테스트 계정을 넣고 **Run Workflow**를 누릅니다. 계정 입력, 제출, 성공 문구 확인까지 통과하는지 봅니다.

**재생 속도.** 기본값은 `0.8`배속으로, 녹화된 1초 간격을 약 1.25초로 늘립니다. 수동 녹화 후 Speed를 `1.0`으로 두면 생성된 스크립트가 VNC에 도착한 마우스 이동, 버튼 누름·뗌 사이의 간격을 사용합니다. 레코더에 포함된 noVNC의 이동 이벤트 전송 간격은 10ms입니다. 브라우저와 입력 장치가 이동 좌표를 더 드물게 전달할 수 있습니다. 이 타이밍은 새로 생성한 재생 스크립트에 적용됩니다.

## RPA Exchange에서 파일 주고받기

VS Code의 **Sandboxes**에서 실행 중인 관리형 샌드박스의 **Start Recording** 또는 **Open Replay Console**을 엽니다. macOS/Linux 확장 호스트에서 실제 VNC 주소가 해당 워크스페이스와 일치하면 인증된 noVNC 사이드바에 **Files → RPA Exchange**가 나타납니다. Recorder Studio와 외부 VNC 대상에서는 이 패널을 제공하지 않습니다.

- 보낼 파일을 **Files**에서 선택하거나 끌어다 놓은 뒤 **Upload**를 누릅니다. 게스트의 **Home → RPA Exchange**에서 열 수 있고, 같은 이름의 파일은 덮어쓰지 않습니다.
- 가져올 파일을 게스트의 **Home → RPA Exchange**에 넣고 **Refresh**를 누른 뒤 다운로드 버튼을 사용합니다.
- 별도의 자체 호스팅 격리 뷰어에서는 파일 전송이 기본적으로 꺼져 있습니다. 관리자가 `RPA_VIEWER_FILES=1`로 활성화하고 지정한 사용자만 접속할 수 있게 설정하세요. VSIX 설정과는 별개입니다.

## 재생 중 자주 쓰는 기능

| 하고 싶은 일 | 조작 |
| --- | --- |
| 같은 앱의 녹화를 묶기 | **Collections → Create**로 컬렉션을 만든 뒤 녹화를 선택하고 **Add selected script**를 누릅니다. 경량 모델이 순서대로 실행할 작업은 별도 파이프라인으로 구성합니다. |
| 사람이 개입해야 하는 키패드 지정 | 녹화 중 **Virtual Keyboard Region → Drag to Select Region**으로 키패드 영역을 지정합니다. 재생이 해당 단계에서 멈추면 화면에서 직접 입력하고 **Done / Resume Replay**를 누릅니다. 중단하려면 **Abort**를 누릅니다. |
| 화면 전환 지연 또는 OCR 실패 확인 | **OCR Retries**로 재시도 횟수를 설정합니다. 실패 시 표시된 영역과 기대 문구를 현재 화면과 비교합니다. **Pause / Resume**은 실행 중인 재생을 일시 정지하거나 이어갑니다. |
| 다른 모델이 녹화를 찾게 하기 | **Script Info & Index**에서 제목, 설명, 대상 앱, 시작 조건을 입력하고 **Save Metadata**를 누릅니다. **Export Index**로 검색용 스크립트 목록을 내보낼 수 있습니다. |

은행 데모에는 레코더 창에서 로그인만 재생하는 실행기가 있습니다. [AltoroJ 좌표 로그인 실행법](../examples/altoroj/README.ko.md)
