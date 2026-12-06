# Rakazo에서 RPA Sandbox MCP 연결하기

[English](rakazo-integration.en.md) · [Google 홈 예제](../../examples/rakazo-google/README.ko.md)

## RPA Sandbox로 CUA 호출을 줄이면서 에이전트 활용하기

에이전트가 GUI를 직접 조작하면 진행 중 화면을 다시 읽고 다음 입력을 여러 번 판단할 수 있습니다. 이 예제에서는 에이전트가 저장된 워크플로를 고르고 결과를 확인하며, 개별 입력과 화면 확인은 RPA Sandbox가 처리합니다. 모델이 개입하는 단계는 줄일 수 있지만, 실제 호출 횟수를 측정한 결과는 아닙니다.

자체 호스팅한 Rakazo 봇으로 RPA Sandbox의 저장된 워크플로를 찾고, 검사하고, 실행할 수 있습니다. Rakazo는 워크플로를 고르고 결과를 읽습니다. RPA Sandbox는 승인된 VNC 데스크톱에 기록된 입력을 보내고 OCR로 화면을 확인합니다.

```text
Rakazo 봇 → 관리자가 허용한 STDIO 명령 → RPA Sandbox → 전용 VNC 게스트
```

Rakazo의 `/api/mcp`는 외부 클라이언트가 Rakazo를 호출하는 주소입니다. Rakazo 봇에서 RPA Sandbox 도구를 쓰려면 Rakazo에서 별도의 MCP 연동을 추가합니다.

## 1. 셀프 호스팅 Rakazo에서는 STDIO 사용

[Compose 설정 파일과 실제 터미널 출력이 포함된 서버 설치 안내](../../examples/rakazo-stdio/README.ko.md)

Rakazo는 기본 설정에서 사설 주소를 쓰는 MCP 커넥터를 거부합니다. Tailscale Serve의 HTTPS도 Rakazo에서 사설 주소로 해석되면 차단됩니다. 아래 예제는 **Rakazo와 RPA Sandbox가 같은 Linux 호스트에 있는 경우**입니다. Mac의 RPA 서버가 자동으로 연결되는 방식은 아닙니다.

1. 서버 운영자가 Rakazo API·워커 양쪽에 RPA Sandbox 전용 실행 명령을 제공하고, 두 서비스에 `MCP_STDIO_ENABLED=true`를 설정합니다.
2. `MCP_STDIO_ALLOWED_COMMANDS`에는 전용 실행 명령의 절대 경로만 추가합니다. 범용 셸·인터프리터를 허용하거나 사설 URL 허용을 전체 사용자에게 켤 필요는 없습니다.

서버 터미널에서, Compose 프로젝트 폴더를 기준으로 두 컨테이너에서 해당 파일을 실행할 수 있는지 확인합니다. 아래 경로는 이 예제에 사용한 경로이며 새 설치에서 자동으로 생기지 않습니다.

```sh
docker compose exec -T api test -x /rpa-bridge/rpa-mcp-relay
docker compose exec -T worker test -x /rpa-bridge/rpa-mcp-relay
```

## 2. Rakazo 관리자 화면에서 등록

검증된 계정의 Rakazo 관리자가 **앱 연결 → MCP 서버 관리 → 서버 추가**에서 **STDIO**를 선택합니다. 운영자가 허용한 명령을 넣고 **연결 테스트**로 도구 목록을 확인합니다. 전용 VNC 게스트에서 시험하려면 먼저 [Google 예제](../../examples/rakazo-google/README.ko.md)를 가져오고, 필요한 경우에만 재생과 OCR을 준비하세요. [Rakazo 공식 STDIO 설정](https://rakazo.com/docs/self-host-integrations/#mcp-servers)

**검증 범위:** 이전 실기에서는 Rakazo API 컨테이너 안의 전용 명령으로 MCP 초기화, 도구 목록 조회, 녹화 재생까지 확인했습니다. Rakazo 계정 등록과 봇 채팅 호출은 검증하지 않았습니다. [예제에 있는 두 캡처](../../examples/rakazo-google/README.ko.md#실제-검증-범위)는 VNC 브라우저 화면이며, 터미널 캡처는 아닙니다.

## 3. 봇 채팅에서 테스트

먼저 웹사이트를 열지 않고 워크플로를 조회합니다.

> RPA Sandbox MCP를 사용해 워크플로 목록을 조회하고 “Google | Open the public homepage”를 검사해 줘. 아직 실행하지 말고, 워크플로 ID와 시작 조건을 알려줘.

VNC 게스트에서 Firefox 또는 Chromium을 활성화한 뒤 아래처럼 요청합니다.

> RPA Sandbox MCP로 방금 검사한 “Google | Open the public homepage” 워크플로만 실행해 줘. 도구 응답을 확인해서 홈 화면이 확인됐는지 알려줘. 검색이나 로그인은 하지 말고, 동의 창이나 CAPTCHA가 나타나면 통과하지 말고 멈춰 줘. 검증이 실패하면 이유를 알려줘.

`rpa_replay_workflow` 결과에 `exit_code: 0`과 Google 주소 및 검색 버튼을 확인했다는 메시지가 함께 나오면 성공입니다. 화면을 직접 확인하려면 게스트의 VNC 뷰어를 여세요. MCP 연결 테스트 성공만으로 워크플로 실행이나 페이지 표시가 확인된 것은 아닙니다.

## RPA Sandbox가 더하는 기능

처음 보는 화면을 탐색하거나 한 번만 할 작업에는 Rakazo의 내장 컴퓨터를 그대로 쓰면 됩니다. 사람이 이미 알고 있는 절차를 반복해야 할 때 RPA Sandbox를 함께 씁니다. 사람이 [noVNC 녹화 툴바](../toolbar.ko.md)에서 마우스와 키보드 입력을 기록하고, OCR 확인 지점을 추가한 뒤 컬렉션으로 내보내 공유할 수 있습니다. 봇은 승인된 워크플로를 골라 실행하고, 매 단계의 클릭과 입력을 새로 판단하지 않아도 됩니다. 화면 확인에 실패하면 게스트를 보고 녹화를 수정한 뒤 다시 실행합니다. 이 예제는 토큰, 실행 시간, 비용 절감량을 측정하지 않았습니다.

## 4. 기존 데스크톱 재사용과 OCR 없는 실행

환경마다 MCP 연결 하나를 두고 VNC 대상·워크스페이스·녹화 폴더를 고정합니다. 이미 준비된 전용 VNC 데스크톱은 재사용하세요. GUI가 필요 없는 스크립트는 기존 Rakazo 샌드박스에서 바로 실행하고, 처음 보는 화면은 Rakazo가 탐색하며, 반복 작업은 RPA Sandbox로 녹화하고 재생합니다. 한 화면에 두 조작 세션을 동시에 붙이지 마세요. Rakazo의 내장 화면이 자동으로 RPA용 VNC 대상이 되지는 않습니다.

OCR을 쓸 수 없다면 [v0.5.34 이상](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/tag/v0.5.34)에서 검토를 거친 [입력 전용 예제](../../examples/rakazo-google/2026-11-30-16-30-01)를 사용합니다.

> RPA Sandbox MCP로 “Google | Send navigation keys (unverified)”만 allow_unverified=true로 실행해 줘. 내가 화면 공유를 승인한 경우에만 마지막 화면을 돌려줘. 종료 코드가 0이어도 페이지가 검증됐다고 말하지 마.

캡처가 승인된 경우에만 `include_image: true`를 추가하세요. 모델이 이미지를 읽지 못하면 사람이 VNC 화면을 확인합니다. 기존 OCR 체크포인트는 건너뛰지 않습니다. OCR 어댑터와 입력 전용 미검증 재생은 서로 다른 경로입니다.

[재생 전후 화면과 실제 검증 범위를 확인하세요.](../../examples/rakazo-google/README.ko.md#실제-검증-범위)

## 문제 해결

- **Google OCR 확인 실패:** 전용 VNC 게스트 화면을 보세요. 동의 창, CAPTCHA, 로그인 화면 또는 주소 표시줄을 숨기는 전체 화면 모드에서는 확인이 실패할 수 있습니다. 성공으로 보고하지 말고 화면을 직접 확인하세요.
