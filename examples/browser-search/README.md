# RPA Sandbox: DuckDuckGo 순수 GUI 검색

녹화 설명란: `MCP-based: RPA Sandbox MCP (VNC + OCR)`.

Firefox나 Chromium을 최대화한 전용 XFCE/VNC 테스트 화면에서 DuckDuckGo를 연다. 화면 OCR로 검색창 위치를 찾고 VNC 마우스로 클릭한 뒤, `LibreOffice Writer`를 입력해 검색한다. 결과 화면에서 검색어와 `libreoffice.org`가 모두 보일 때만 성공으로 처리하고 RPA 녹화에 OCR 체크포인트 두 개를 추가한다. 검색 결과는 클릭하지 않는다.

Selenium, Playwright, DOM, 웹 검색 API, HTTP 직접 요청은 사용하지 않는다. 검색어는 리플레이에 남으므로 공개 예제만 입력한다. 인식이 모호하거나 CAPTCHA·접속 오류가 보이면 더 조작하지 않는다.

## 실행

1. 전용 게스트에 영어 Firefox 또는 Chromium을 최대화하고 VNC 화면을 **1920×1080 / 100%**로 맞춘다. 개인 프로필 대신 빈 테스트 프로필을 쓴다. 첫 실행 팝업은 미리 닫는다.
2. [RPA Sandbox v0.5.46](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/tag/v0.5.46) MCPB를 풀고 패키지 안내대로 OCR과 VNC를 준비한다. 스크립트를 RPA Sandbox와 같은 Python 환경에서 실행한다. VNC는 로컬에서 접근 가능해야 한다. 포트가 다르면 `--port`를 지정한다. 인증이 필요하면 RPA Sandbox 설정을 사용한다.
3. `BUNDLE`을 위에서 풀어 놓은 MCPB의 절대 경로로 바꾼다.

```sh
BUNDLE=/absolute/path/to/unpacked-mcpb
python duckduckgo_rpa.py --mcpb-dir "$BUNDLE" --check-tools
python duckduckgo_rpa.py --mcpb-dir "$BUNDLE" --out ./duckduckgo-demo
```

검색어와 확인할 도메인은 각각 `--query`, `--expect-domain`으로 바꿀 수 있다. 빈 검색창에 OCR로 읽을 글자가 없으면 스크린샷에서 확인한 입력 칸의 중심 좌표를 `--search-box X Y`로 지정할 수 있다. 이때에도 DuckDuckGo 주소와 홈페이지 중앙 로고의 텍스트를 확인해야 클릭한다. 다른 해상도 또는 확대율에는 기존 좌표를 재사용하지 않는다.

성공 시 `duckduckgo-demo/recordings/`에 RPA Sandbox가 만든 재생용 Python·Robot·메타데이터가 생긴다. 실패 시 나온 부분 기록은 진단용이며 완료본이 아니다. 이 녹화는 MP4가 아니라 재생 가능한 입력 기록이다.

## 실화면 영상과 PR #8 녹화 체크리스트

별도의 영상도 남길 경우 전용 게스트에서 화면 녹화를 켠 다음 실제 실행한다. 일곱 개 흐름마다 영상과 RPA 내보내기를 따로 보관한다.

| 흐름 | 영상에 남길 장면 및 통과 기준 |
|---|---|
| DuckDuckGo | OCR로 찾은 검색창을 클릭하고 입력한 검색어와 공식 결과가 함께 나오는 화면 |
| Writer 생성 | ODT를 저장하고 다시 열어 같은 제목 확인 |
| Writer 편집 | 원본은 그대로 두고 복사본을 다시 열어 새 문단 확인 |
| Calc 매크로 | Python/UNO 매크로 실행 후 B5 값 1615, 천 단위와 굵게 확인 |
| Evolution 일정 조회 | 합성 로컬 캘린더를 내보내고 지정 범위의 종일·시간제 일정 확인 |
| Evolution 일정 추가 | 합성 로컬 캘린더에 지정 시간 일정 1건만 추가, 초대 없음 |
| Evolution 메일 | 안 읽은 테스트 메일 2건, 일정 충돌과 대안 시간, 답장 초안 재열기; 발송 없음 |

Office와 Evolution의 실행 명령 및 테스트 데이터는 [PR #8](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/pull/8)의 `examples/desktop-office/README.md`에 있다. 실제 계정이나 개인 화면은 녹화하지 않는다. 영상은 재생해서 조작과 최종 화면이 보이는지 확인한 뒤 공유한다.

## 검증 상태

`python -m unittest -v`로 모의 화면 기반 테스트를 실행한다. 실제 VNC에서의 OCR 라벨·좌표, 검색 결과, 내보내기와 영상은 아직 검증되지 않았다.
