# AltoroJ 모의 은행 컬렉션

[English](README.md) · [데스크톱 이체 영상](../../docs/media/altoroj/altoroj-collection.mp4) · [Robot Framework 설치 영상](../../docs/media/sandbox/robot-vnc-setup.mp4)

에이전트가 고객용 화면에서 이체를 준비하고, 승인을 기다렸다가 돈이 어느 계좌로 이동했는지 검증하는 예제입니다. **AltoroJ | Banking**에는 재생 스크립트 4개가 있고, **AltoroJ | Onboarding**은 데모 고객과 두 계좌를 만듭니다. 로그인은 레코더의 VNC 키 입력과 좌표 클릭으로 실행합니다. 계좌 생성·잔액 조회·이체는 WebDriver로 조작하고, 렌더링된 잔액과 완료 문구를 RPA Sandbox OCR로 확인합니다. VNC로 같은 화면을 볼 수 있습니다. AltoroJ 자체에도 REST API가 있지만 이 예제의 고객·이체 작업은 웹 화면에서 수행합니다. [AltoroJ 원본](https://github.com/HCL-TECH-SOFTWARE/AltoroJ)

| 단계 | 확인할 내용 |
| --- | --- |
| 로그인 | 새 브라우저 세션에서 고객의 계좌 요약 화면을 엽니다. |
| 잔액 조회 | 당좌(Checking)와 저축(Savings) 계좌의 표시 금액을 OCR로 읽습니다. |
| 이체 준비 | 출금·입금 계좌 번호와 현재 잔액, 금액을 확인합니다. 폼에 입력한 채 멈춥니다. |
| 제출과 대조 | 승인된 폼을 한 번 제출하고 완료 문구, 양쪽 잔액 변화, 새 거래 ID 두 개를 확인합니다. |

![실제 데모 고객의 거래 내역에서 확인한 출금·입금 쌍](../../docs/media/altoroj/altoroj-history.png)

## macOS에서 실습 환경 시작

Podman 머신을 시작한 뒤 저장소 루트에서 실행합니다. MCP 서버와 동일한 Python 환경을 사용하세요. macOS OCR에는 Apple Command Line Tools가 필요합니다. 로컬 Podman pod 안에서 체크섬을 검증한 **공식 v3.4 WAR**를 Tomcat으로 실행합니다. 은행 웹 서버는 pod 내부에서만 접근할 수 있고 Mac의 루프백에는 브라우저 제어와 VNC 포트만 엽니다.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt -r examples/altoroj/requirements.txt
examples/altoroj/lab/start.sh
export ALTORO_RUN_DIR="$HOME/.local/state/rpa-altoro"
export RPA_VAR_ALTORO_USER=rpa_demo
printf 'Choose a lowercase disposable demo password (up to 20 characters): '
read -rs RPA_VAR_ALTORO_PASSWORD
printf '\n'
export RPA_VAR_ALTORO_PASSWORD
```

새 데모 전용 비밀번호는 대문자와 앞뒤 공백 없이 1–20자로 지정합니다. 이 실습에는 영문 소문자와 숫자 조합을 사용하세요. **AltoroJ v3.4는 고객 생성 시 원문을 저장하지만 로그인 시 입력 비밀번호를 소문자로 바꿉니다.** 따라서 대문자가 포함되면 고객 생성은 성공해도 로그인하지 못할 수 있습니다. 예제는 브라우저를 열거나 고객을 만들기 전에 이를 검사하며, 입력값을 출력하거나 임의로 변환하지 않습니다. 새 테스트 고객에는 새 소문자 비밀번호를 선택하고 실제 계정 비밀번호는 재사용하지 마세요.

관리자 계정은 원본의 실습용 기본값을 사용합니다. 관리자 비밀번호를 변경했다면 `RPA_VAR_ALTORO_ADMIN_PASSWORD`로 전달하세요. VNC 뷰어의 주소는 `127.0.0.1:5905`, Selenium 이미지의 기본 VNC 비밀번호는 `secret`입니다. **게스트 브라우저**에서 은행 주소는 `http://127.0.0.1:8080/altoromutual/`입니다.

## 레코더 웹 화면에서 로그인 재생

계좌를 만든 뒤 게스트 데스크톱에서 Chromium을 열어 전면에 두고, 위에서 설정한 고객 계정 환경변수를 유지한 채 실행합니다.

```sh
python examples/altoroj/login_viewer.py
```

레코더 웹 화면에서 선택된 **AltoroJ | Sign in**의 **Replay**를 누릅니다. 레코더가 VNC 키 입력으로 주소창에 로그인 주소를 입력하고, 화면에서 읽은 두 라벨을 기준으로 아이디 칸, 비밀번호 칸, 로그인 버튼 좌표를 클릭합니다. 클릭 전 기본 대기 시간은 4초이며 `ALTORO_CLICK_PAUSE`로 조절합니다. 성공하면 OCR로 **Hello RPA Demo**를 확인하고 화면을 열어 둡니다.

## 고객·계좌 생성과 실습 잔액 준비

```sh
robot -d results/altoro-onboard examples/altoroj/2026-11-28-18-55-00/
examples/altoroj/lab/opening-deposit.sh
```

첫 명령은 **Edit Users**에서 고객과 누락된 계좌를 만들고, 해당 고객으로 다시 로그인해 두 계좌를 확인합니다. 원본 앱의 신규 계좌 잔액은 0입니다. 두 번째 명령은 이 실습용 Tomcat을 잠시 중지하고, 전용 볼륨의 빈 당좌 계좌에 **개설 잔액 $100과 거래 기록 한 건**을 넣은 뒤 재시작합니다. 이미 잔액이나 거래 내역이 있으면 중복 입금하지 않습니다. 이체 단계에서는 이 초기화 도구를 사용하지 않습니다.

## 이체 준비, 승인, 결과 확인

출금·입금 계좌 종류와 금액을 지정합니다. 반대 방향을 시험할 때는 계좌 종류를 바꾸고 저축 계좌 잔액 이내의 금액을 선택합니다.

```sh
export RPA_VAR_ALTORO_FROM=Checking RPA_VAR_ALTORO_TO=Savings RPA_VAR_ALTORO_AMOUNT=12.34
export RPA_RECORDER_FILE="$PWD/sample-rpa/gui_recorder-v7.py"
export RPA_PYTHON="$PWD/.venv/bin/python"
robot -d results/altoro-review examples/altoroj/pipelines/dea00000000000000000000000000001/workflow.robot
cat "$ALTORO_RUN_DIR/review-summary.json"
```

요약의 두 계좌 번호와 금액을 VNC 화면 또는 같은 디렉터리의 `prepared.png`와 대조합니다. **여기서 멈추면 이체는 제출되지 않습니다.** 해당 건을 승인할 때만 요약에 있는 토큰을 입력하고 다음 파이프라인을 실행합니다.

```sh
printf 'Approved review token: '
read -r RPA_VAR_ALTORO_APPROVAL
export RPA_VAR_ALTORO_APPROVAL
robot -d results/altoro-transfer examples/altoroj/pipelines/dea00000000000000000000000000002/workflow.robot
cat "$ALTORO_RUN_DIR/review-summary.json"
```

승인은 해당 브라우저 세션·탭·계좌·금액에 연결됩니다. 제출 직전에 잔액을 다시 읽고 클릭 전에 시도 상태를 기록합니다. 클릭 이후 오류가 나면 영수증과 내역부터 확인하세요. 같은 건을 재실행해도 결과만 확인하며, 검증이 끝난 건은 기존 거래 ID를 반환합니다. 상태 디렉터리에는 브라우저 세션 식별자와 화면 캡처가 있으므로 실습 환경·에이전트별로 나누고 비공개로 둡니다.

## MCP에서 실행

MCP 프로세스에 `RPA_RECORDINGS_DIR`을 `examples/altoroj`의 **절대 경로**로 설정하고 위 입력 변수를 전달합니다. `rpa_list_collections`에서 **AltoroJ | Banking** 4개와 **AltoroJ | Onboarding** 1개를 확인합니다. 개별 단계는 `rpa_replay_workflow`, 파이프라인은 `rpa_run_pipeline`과 위의 두 ID로 실행합니다. 이체 준비 결과를 검토한 뒤에만 에이전트에 승인 토큰을 전달하세요.

실제 검증에서는 당좌 → 저축 **$12.34**, 저축 → 당좌 **$2.00**을 이체했습니다. 최종 잔액은 각각 **$89.66**, **$10.34**였습니다. 잘못된 승인은 제출 전에 중지됐습니다. 성공한 승인을 다시 실행해도 같은 거래 ID가 반환됐고, 거래 내역을 다시 열어 개설 입금 1건과 두 이체의 출금·입금 4건만 있는 것을 확인했습니다.

중지는 `podman pod stop altoro-rpa-demo`, 재시작은 `podman pod start altoro-rpa-demo`입니다. 재시작 뒤에는 브라우저에 새로 로그인합니다. 이전 제출 결과가 불명확하다면 신규 이체를 시작하기 전에 해당 거래 내역을 대조하세요.
