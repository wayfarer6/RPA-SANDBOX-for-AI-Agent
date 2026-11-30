# 문서·캘린더 MCP가 직접 처리하지 않는 데스크톱 작업 예제

RPA Sandbox로 LibreOffice Writer에서 문서를 새로 만들고 복사본을 편집하는 흐름, Excel VBA 예제를 Python/UNO로 옮겨 Calc에서 실행하는 흐름, Evolution으로 일정을 읽고 추가하는 흐름을 녹화한다. 개인 계정이나 Google MCP 없이 합성 데이터로만 실행한다.

## 준비

1. 전용 Ubuntu XFCE/VNC 테스트 게스트에 LibreOffice Writer/Calc, Python 스크립트 공급자, Evolution을 준비한다. 게스트 디스플레이는 **1920×1080, 100%**, RPA Display Scale은 **1.0**, 앱 언어·파일 선택기는 **영어(en-US)/GTK**, 앱 창은 최대화한다. XFCE에서는 창 제목 표시줄을 더블클릭해 최대화하고, 이미 최대화됐다면 유지한다. Writer/Calc는 시작 마법사와 팁을 닫아 둔다.
2. [RPA Sandbox v0.5.33](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/tag/v0.5.33) MCPB를 별도 디렉터리에 풀고, RPA Sandbox 빠른 시작 가이드대로 VNC 및 OCR 환경을 설정한다. 같은 Python 환경에 이 예제의 의존성(`pip install -r requirements.txt`)을 추가한다. VNC 인증이 필요하면 RPA 설정 또는 보호된 환경변수를 사용한다.
3. 호스트 전용 작업 폴더를 게스트에도 별도로 연결한다. 예시 게스트 경로는 `/home/rpa/demo`다. 전체 홈이나 개인 폴더를 공유하지 않는다.
4. 아래 명령에서 호스트 작업 폴더와 풀어 놓은 MCPB 경로를 지정한다. 준비 명령을 실행한 뒤 게스트에서 산출물과 같은 경로가 보이는지 확인한다.

```sh
WORK=/absolute/path/to/empty-office-demo
BUNDLE=/absolute/path/to/unpacked-mcpb
python office_demo.py prepare --work "$WORK"
```

- 매크로는 `fixtures/monthly_total.py`를 검토한 뒤 **새 LibreOffice 프로필**의 `user/Scripts/python/`에 넣는다. 게스트에서 `soffice -env:UserInstallation=file:///absolute/disposable-profile --calc`로 같은 프로필을 열고 Python 공급자가 설치됐는지 확인한다. 작업 폴더와 프로필이 모두 로컬이면 준비 명령의 `--profile /absolute/disposable-profile`로 초기에 놓을 수도 있다. 매크로 보안 수준은 변경하지 않는다.
- Evolution에서 계정 없는 테스트 프로필을 열고 `RPA Demo Local`이라는 **쓰기 가능한 로컬 캘린더**를 만든다. 최초 한 번만 파일 가져오기에서 `calendar-fixture.ics`를 이 테스트 캘린더로 가져온다. 다른 캘린더는 숨긴다. 이름이 같은 캘린더가 둘이면 중단한다.

## 녹화 및 검증

아래 공통 옵션에 다른 호스트나 포트를 사용한다면 `--host`, `--port`를 추가한다. 표시된 앱을 먼저 열고 최대화한 다음 해당 명령을 하나씩 실행한다.

```sh
opts=(--work "$WORK" --mcpb-dir "$BUNDLE" --guest-path /home/rpa/demo)
python office_demo.py writer-create "${opts[@]}"
python office_demo.py writer-edit "${opts[@]}"
python office_demo.py calc-macro "${opts[@]}"
python office_demo.py calendar-read "${opts[@]}" --first 2026-12-03 --last 2026-12-03
python office_demo.py calendar-add "${opts[@]}" \
  --title 'RPA demo appointment' --start '2026-12-03T14:00:00+09:00' --end '2026-12-03T14:30:00+09:00'
```

| 단계 | 확인할 결과 |
|---|---|
| Writer 생성 | 새 문서에 제목 한 줄, ODT 저장 후 다시 열기 |
| Writer 편집 | 원본은 그대로, 복사본에는 새 문단 한 줄, 다시 열어 확인 |
| Calc 매크로 | B5 = 1615, 천 단위 구분과 굵게가 보존된 ODS 복사본 |
| Evolution 읽기 | 내보낸 ICS에 샘플 두 건, 10:00–10:30(KST) 일정과 종일 일정 구분 |
| Evolution 추가 | 14:00–14:30(KST) 일정 한 건, 재실행해도 하나만 존재, 초대 없음 |

- 날짜를 직접 입력해 만든 ICS를 Evolution GUI로 가져온다. 날짜/시간을 OCR로 추정하지 않는다. 일정 조회는 [Evolution의 iCalendar 내보내기](https://help.gnome.org/evolution/exporting-data-calendar.html)를 이용한다. 반복 일정과 시간대가 없는 시각은 이 예제 범위가 아니다.
- GUI 동작은 MCP의 `rpa_record_*` 도구가 VNC로 입력·녹화한다. 앱 UI와 OCR이 다르면 다음 단계로 넘어가지 않는다. LibreOffice GTK 파일 선택기, Run Macro 메뉴 및 Evolution 가져오기 마법사의 라벨은 설치 버전에 따라 바뀔 수 있다. 실패하면 화면과 해당 단계부터 확인한다.
- `recordings/`에 생성된 고정 좌표 기록은 같은 상태의 샌드박스에서만 재사용한다. 부분 기록, 고정 파일명이 담긴 기록, 일정 추가 기록은 그대로 재실행하지 않는다. 새 날짜/시간에는 위의 검증 포함 드라이버를 다시 실행한다. 디렉터리 전체나 실제 화면이 담긴 파일을 공개 저장소에 커밋하지 않는다.
- 홍보 클립은 실제 GUI에서 성공한 뒤 녹화한다. 추천 구성: Writer 저장→다시 열기, Calc VBA 이식→실행 결과, Evolution 조회→테스트 일정 하나 추가. 코드는 먼저 검토 가능하게 제공하되 영상이나 실기기 검증을 완료하기 전에는 통과로 표시하지 않는다.

## 회귀 테스트

```sh
python -m unittest -v
```

단위 테스트는 문서 픽스처/원본 보존 검증, OCR 중복 좌표 차단, 합성 VBA 예제의 Python 동작, ICS 날짜·시간대와 UID를 확인한다. 실제 VNC/LibreOffice/Evolution 검증은 별도다.

## Evolution 메일 현황 → 일정 충돌 확인 → 답장 초안

1. 별도 **오프라인 테스트 프로필**에 `reviewer@example.invalid`라는 가짜 작성자만 설정한다. 실사용 주소나 SMTP 계정은 등록하지 않고, 게스트의 외부 메일 전송 경로도 끈다. Drafts는 로컬 폴더를 사용한다.
2. [Evolution 파일 가져오기](https://help.gnome.org/evolution/import-single-files.html)로 준비 명령이 만든 `demo-inbox.mbox`를 **On This Computer → RPA Demo Inbox**에 한 번만 가져온다. 읽지 않은 메일은 Schedule Request와 Weekly Digest 두 건, Archived Note는 읽음 상태로 맞춘다. 메시지 목록과 미리보기 창을 함께 표시하고 답장은 인용문 위에 쓰도록 설정한다. 최신 준비 명령 전에 만든 작업 폴더에는 `fixtures/demo-inbox.mbox`를 복사할 수 있다.
3. 기존 캘린더 픽스처를 가져온 상태에서 Evolution을 최대화하고 메일 목록의 필터를 All Messages로 둔다.

```sh
python office_demo.py mail-draft "${opts[@]}"
```

흐름: 읽지 않음 필터에서 두 샘플 제목 확인 → 일정 요청 확인 → Evolution에서 캘린더를 ICS로 내보내 충돌 계산 → 보낸 사람에게 답장 → **Save Draft** → Drafts에서 다시 열어 확인. 기본 픽스처의 10:15–10:45(KST) 요청은 10:00–10:30 일정과 겹쳐 10:30–11:00을 제안한다. 종일 표시 일정은 투명(`TRANSP:TRANSPARENT`)이므로 가용시간을 막지 않는다.

전송·Outbox 큐 등록·실제 메일 계정 접근은 범위 밖이다. 이미 같은 제목의 초안이 보이면 중단한다. 미리보기나 초안 자동 저장이 읽음 상태나 Drafts에 영향을 줄 수 있으므로 실패 후 재시도하기 전에 로컬 폴더를 확인한다. 메일 MCP가 연결된 경우 일반 검색에는 활용할 수 있지만, 이 예제는 메일 MCP 없이 Evolution의 로컬 폴더를 시연한다. 아직 실제 Evolution 화면에서 녹화·재생 검증은 하지 않았다.

## Writer·Calc·Impress: GUI와 CLI 선택

GUI 워크플로의 설명란(메타데이터와 Robot 설명)에 `MCP-based: RPA Sandbox MCP (VNC + OCR)`를 넣는다. CLI는 `LibreOffice UNO CLI (no MCP)`로 구분하며, 실제 사용하지 않은 MCP는 표기하지 않는다.

| 앱 | GUI 녹화 | CLI 산출물 |
|---|---|---|
| Writer | `writer-create`, `writer-edit`: ODT 생성·복사본 편집·재열기 | 문단을 추가한 ODT 복사본과 원본 |
| Calc | `calc-sheet`: 표와 SUM 수식 생성, 값 변경 후 복사본 저장·재열기. `calc-macro`는 별도 예제 | SUM 수식이 유지된 ODS 원본과 복사본. B4를 75에서 100으로 바꿀 때 B5는 1615에서 1640 |
| Impress | `impress-slides`: 새 프레젠테이션에 슬라이드 2장 작성, ODP 저장 후 슬라이드 쇼에서 확인 | 슬라이드 1장 ODP 원본과 2장 ODP 복사본 |

### GUI: MCP로 실제 입력·녹화

앞에서 준비한 XFCE/VNC 데스크톱에서 Writer·Calc·Impress를 하나씩 열고 최대화한다. Impress는 새 문서에서 제목 입력칸이 보이는 기본 레이아웃으로 두고 템플릿 선택기만 미리 닫는다. 작업은 VNC와 화면 OCR로만 한다. UI가 예상과 다르면 누르거나 입력하지 않고 중단한다.

```sh
python office_demo.py writer-create "${opts[@]}"
python office_demo.py writer-edit "${opts[@]}"
python office_demo.py calc-sheet "${opts[@]}"
python office_demo.py impress-slides "${opts[@]}"
```

GUI의 `recordings/`에는 성공한 실행의 RPA 재생 파일이 담긴다. 실패 후 나온 부분 기록은 진단용이며, 같은 해상도·초기 화면 조건이 아니면 재생을 검증하지 않은 상태로 취급한다.

### CLI: 화면 없이 실행하는 LibreOffice UNO

Linux 게스트에 `libreoffice-writer`, `libreoffice-calc`, `libreoffice-impress`, `python3-uno`를 설치한다. 시스템 Python으로 실행해야 UNO 모듈을 가져올 수 있다.

```sh
/usr/bin/python3 cli_office_flows.py all --work /absolute/path/to/empty-cli-demo
# all 대신 writer, calc, impress를 지정하면 한 앱만 실행
```

CLI는 외부 포트 대신 전용 로컬 UNO 파이프와 버리는 LibreOffice 프로필을 쓴다. 합성 원본을 만들고 다시 연 뒤 복사본을 수정·저장·재열기하며, 원본 체크섬과 각 파일의 내용을 별도로 검사한다. 매크로와 외부 링크 갱신은 끈다. CLI 실행은 화면 조작이나 RPA 리플레이 녹화로 집계하지 않는다. 기존 LibreOffice MCP가 연결돼 있으면 해당 도구로 지원되는 파일 작업을 호출할 수 있지만, 이 예제는 MCP가 없어도 실행된다. RPA Sandbox MCP는 GUI 단계에만 필요하다.

## Microsoft Office 형식으로 저장: DOCX · XLSX · PPTX

앞 단계에서 만든 합성 편집본 `writer-edited.odt`, `calc-edited.ods`, `impress-edited.odp`를 사용한다. 확장자만 바꾸는 대신 [LibreOffice OOXML 내보내기 필터](https://help.libreoffice.org/latest/en-US/text/shared/guide/convertfilters.html)를 선택한다.

| 원본 | Microsoft Office 출력 | 재열기 검증 |
|---|---|---|
| Writer ODT | `word-demo.docx` | 두 문단 보존 |
| Calc ODS | `excel-demo.xlsx` | B5에 `SUM(B2:B4)`와 계산값 1640이 보존 |
| Impress ODP | `powerpoint-demo.pptx` | 두 슬라이드의 제목과 순서 보존 |

### LibreOffice UNO CLI (no MCP)

```sh
/usr/bin/python3 office_ooxml_flows.py all \
  --source-dir /absolute/path/to/cli-demo \
  --output-dir /absolute/path/to/new-office-exports
```

`all` 대신 `writer`, `calc`, `impress`를 지정할 수 있다. 실제 OOXML 패키지와 내용 검증 후 LibreOffice로 다시 연다. 원본의 수정 시간과 SHA-256은 바뀌지 않아야 하며, 같은 이름의 출력 파일을 덮어쓰지 않는다. 매크로 없는 DOCX/XLSX/PPTX만 포함하며, Microsoft Office 앱에서의 호환성 검증과는 별개다.

### GUI: MCP-based · RPA Sandbox MCP (VNC + OCR)

전용 1920×1080 영어 GTK 게스트에서 해당 LibreOffice 앱을 최대화해 둔다. 게스트에서도 접근 가능한 대응 경로를 넘긴다. Save As의 형식 목록에서 실제 확장자가 보이는 항목만 선택한다. 형식 보존 대화상자가 있으면 요청한 MS Office 형식만 유지하고, 저장 후 독립 파일 검증과 GUI 재열기를 모두 시도한다.

```sh
python gui_ooxml_flows.py writer \
  --source-dir /host/share/cli-demo --output-dir /host/share/gui-exports \
  --guest-source-dir /guest/share/cli-demo --guest-output-dir /guest/share/gui-exports \
  --mcpb-dir "$BUNDLE" --port 5900
```

CLI와 GUI의 검증 결과는 따로 집계한다. GUI 형식 선택이나 재열기에 실패하면 부분 기록을 정상 녹화로 배포하지 않는다.
