# Rakazo와 RPA Sandbox로 Google 홈 열기

[English](README.md) · [Rakazo 연동 방법](../../docs/integrations/rakazo-integration.ko.md)

전용 Linux VNC 브라우저에서 공개 Google 홈페이지를 엽니다. Selenium이나 Playwright, HTTP 요청이 아닌 RPA Sandbox의 VNC 키 입력을 사용합니다. 검색어나 로그인 정보를 입력하거나 안내창을 통과하지 않습니다.

1. 테스트 게스트에서 Firefox 또는 Chromium을 열고 주소창이 보이게 합니다. 화면을 1280 × 800, 배율을 100%로 설정하고 영어·한국어 OCR을 먼저 초기화합니다.
2. `2026-11-30-16-30-00` 폴더를 MCP 서버에 설정된 녹화 폴더로 복사합니다. Rakazo에서 데모 봇에 RPA Sandbox를 연결합니다.
3. 데모 봇에 **Google | Open the public homepage** 워크플로를 찾아 검사하고 실행하라고 요청합니다. 도구 응답의 종료 코드가 `0`이고 VNC 화면에서 Google 주소와 검색 버튼을 확인했다는 메시지가 있으면 성공입니다.

예시 프롬프트:

> RPA Sandbox MCP로 “Google | Open the public homepage” 워크플로만 검사하고 실행해 줘. 화면이 확인됐는지 알려줘. 검색하거나 로그인하지 말고, 동의 창이나 CAPTCHA, 오류가 나타나면 멈추고 알려줘.

VNC 뷰어에서도 같은 화면을 직접 확인할 수 있습니다. 동의 창 때문에 검색 버튼이 나타나지 않으면 아무것도 클릭하지 않고 종료합니다. 필요하면 사용자가 화면의 안내를 확인한 뒤 다시 실행할 수 있습니다.

## Robot Framework에서 실행

같은 VNC 대상을 환경에 설정한 뒤 RPA Sandbox의 Python 환경에서 실행합니다. 녹화를 저장소 밖으로 복사했다면 `RPA_RECORDER_FILE`에 설치된 `server/gui_recorder-v7.py`의 경로를 지정합니다.

```sh
python -m robot --outputdir results/rakazo-google examples/rakazo-google
```


## 실제 검증 범위

캡처는 VNC로 접근한 격리된 Chromium 화면입니다. Rakazo API 컨테이너 안의 연결 명령으로 MCP 초기화, 도구 조회, 녹화 검사와 재생을 검증했습니다. Google 주소와 검색 버튼이 OCR로 확인되어 `exit_code: 0`이 반환됐습니다. MCP 연결 경로와 재생을 검증한 결과이며, Rakazo 계정의 MCP 등록이나 봇 채팅에서의 실행까지 확인한 것은 아닙니다.

![재생 전 VNC 데스크톱에서 열린 Chromium](../../docs/media/rakazo/01-browser-ready.png)
![재생 후 OCR 확인을 통과한 Google 홈](../../docs/media/rakazo/02-google-verified.png)

[입력 전용 예제](2026-11-30-16-30-01)는 [v0.5.34 이상](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/tag/v0.5.34)과 명시적인 `allow_unverified: true`가 필요합니다. 마지막 화면을 공유해도 되는 경우에만 `include_image: true`를 추가하세요. 키 입력 작업의 종료 코드가 0이어도 실행 기록은 `unverified`로 남습니다.
