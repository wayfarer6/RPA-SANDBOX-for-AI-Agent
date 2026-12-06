# Mac에서 OpenBot과 RPA Sandbox 연결하기 (Tailscale 없이)

[English](openbot-local.en.md) · [데스크톱 설치 안내](../../desktop-app.ko.md)

**같은 Mac에서** OpenBot Desktop과 RPA Sandbox Desktop을 실행하면, Tailscale·VPS·공개 URL 없이 연결할 수 있습니다. OpenBot에서 원격 또는 가입한 서버가 아니라 **이 Mac에서 실행되는 서버와 에이전트**를 선택하세요. 아래의 `127.0.0.1`은 MCP에 접속하는 컴퓨터 자신을 가리킵니다.

## 중요: 공유 Vault에서는 UUID와 토큰을 에이전트별로 지정하세요

OpenBot의 **Saved items → API keys**에서 샌드박스마다 아래처럼 두 항목을 만들고, 각 항목은 담당 에이전트에게만 지정하세요. **All agents**로 두지 마세요.

| 담당 에이전트 | UUID 항목 이름 | 토큰 항목 이름 |
| --- | --- | --- |
| Atlas | `RPA_SANDBOX_ID_ATLAS` | `RPA_SANDBOX_TOKEN_ATLAS` |
| Sage | `RPA_SANDBOX_ID_SAGE` | `RPA_SANDBOX_TOKEN_SAGE` |

에이전트는 자기 두 항목만 사용하고 공용 키나 다른 에이전트의 값을 읽거나 덮어쓰지 않습니다. 항목 하나가 빠져 있거나 자격이 맞지 않으면 자동으로 새 샌드박스를 만들지 말고 운영자에게 확인하세요. OpenBot은 에이전트가 같은 시스템 계정으로 실행될 수 있음을 Vault에 안내합니다. 개별 할당과 키 이름은 실수를 줄이지만, 그런 구성에서 API 키 파일에 대한 접근 차단을 보장하지 않습니다. 서로 신뢰하지 않는 에이전트는 운영 환경이나 시스템 계정을 분리하세요.

이 설정은 [UUID·토큰 격리 모드](../../sandbox/isolated-sandboxes.ko.md)에 해당합니다. 아래의 개인 워크스페이스 조회 예제와는 별도이므로 서버를 시작하기 전에 사용할 모드를 고르세요.

## 1. RPA Sandbox에서 로컬 HTTP 서버 켜기

1. RPA Sandbox를 열고 워크플로가 들어 있는 workspace를 선택합니다.
2. **Agent Connection → Connect by URL**을 엽니다. 아래의 개인 워크스페이스 조회를 연습할 때는 **Private sandboxes for agents (UUID + token)**를 끕니다. **Advanced URL Options**에서 **Local HTTP port**는 `8787`로 두고 **Tailscale HTTPS address (optional)**는 비워 둡니다.
3. **Start HTTP → Check Locally**를 누릅니다. 첫 확인은 기본값인 조회 전용으로 하고 **Allow approved replay and screen access**는 끈 채로 둡니다.
4. **Copy URL**과 **Copy HTTP Token**으로 연결 정보를 복사합니다. 서버가 켜져 있도록 창을 열어 두세요.

## 2. OpenBot Desktop에서 MCP 서버 추가하기

1. **Marketplace → Apps → Add custom**에서 URL로 연결하는 MCP 서버를 추가합니다. 전송 방식을 고를 수 있으면 **Streamable HTTP**를 선택합니다.
2. 이름은 `RPA-Sandbox`로 적고 복사한 URL을 붙여넣습니다. 개인 모드의 예시는 `http://127.0.0.1:8787/mcp/default`입니다. 격리 모드에는 그때 복사한 주소를 그대로 쓰고, 인증이 필요한 도구 호출에는 샌드박스의 UUID·토큰을 별도로 사용하세요.
3. **Headers**에 헤더 이름 `Authorization`, 값은 `Bearer <토큰>`을 입력합니다. 한 줄 입력란이면 `Authorization: Bearer <토큰>` 형식으로 넣습니다. 꺾쇠까지 실제 토큰으로 바꾸고 `Bearer` 뒤에는 공백 하나를 둡니다. 토큰을 주소나 에이전트 채팅에 넣지 마세요.
4. 저장한 뒤 **연결 테스트 (Test connection)**를 누릅니다. 연결을 켜고 테스트할 로컬 에이전트가 사용할 수 있게 지정합니다.

![이전 OpenBot Desktop의 RPA Sandbox MCP 연결 상세 화면. Mac 로컬 주소, 사용 중 상태, 연결 테스트 버튼이 보입니다.](../../media/integrations/openbot-local-mcp-macos.png)

## 3. 새 채팅에서 실제 도구 호출 확인하기

```text
OpenBot에 연결된 RPA Sandbox MCP의 rpa_list_workflows를 실제로 한 번 호출해줘.
성공하면 반환된 워크플로 수와 이름을, 실패하면 오류를 알려줘.
워크플로를 실행하거나 화면을 조작하지는 마.
```

연결 테스트와 실제 도구 호출은 별개입니다. 채팅의 도구 실행 기록에서 호출 성공을 확인하세요. 실행 기록에 성공으로 표시되면 목록이 비어 있어도 연결은 된 것입니다.

- **401 Unauthorized:** 현재 RPA 창에서 토큰을 다시 복사하고 헤더 오타와 공백을 확인하세요. HTTP 서버를 재시작하면 새 토큰이 생깁니다.
- **연결 거부:** RPA Sandbox에서 `8787`과 **Running** 상태를 확인하세요. OpenBot이 이 Mac의 로컬 서버를 사용 중인지도 확인하세요.
- **연결 테스트만 통과:** 연결이 켜져 있고 해당 에이전트에 허용되어 있는지 확인한 후 새 채팅에서 다시 조회하세요.

**이전 검증 환경:** macOS의 OpenBot Desktop 0.81.2와 RPA Sandbox Desktop 0.1.12를 사용했습니다. 이 가이드는 같은 Mac에서의 연결과 조회에 한정되며 원격 서버나 워크플로 재생을 다루지 않습니다.

홈서버의 OpenBot 내장 브라우저에서 샌드박스 화면을 열려면 [SSH 뷰어 설정](../../openbot-ssh-viewer.ko.md)을 참고하세요.
