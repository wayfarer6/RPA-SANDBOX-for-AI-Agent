# Mac에서 OpenBot과 RPA Sandbox 연결하기 (Tailscale 없이)

[English](openbot-local.en.md) · [RPA Sandbox Desktop 0.1.12 다운로드](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/tag/desktop-v0.1.12)

**같은 Mac에서** OpenBot Desktop과 RPA Sandbox Desktop을 실행하면, Tailscale·VPS·공개 URL 없이 연결할 수 있습니다. OpenBot에서 원격 또는 가입한 서버가 아니라 **이 Mac에서 실행되는 서버와 에이전트**를 선택하세요. 아래의 `127.0.0.1`은 MCP에 접속하는 컴퓨터 자신을 가리킵니다.

## 1. RPA Sandbox에서 로컬 HTTP 서버 켜기

1. RPA Sandbox를 열고 워크플로가 들어 있는 workspace를 선택합니다.
2. **MCP Server → Connect by URL**을 엽니다. **Local HTTP port**는 `8787`, **Tailscale HTTPS address**는 비워 둡니다.
3. **Start HTTP → Check locally**를 누릅니다. 첫 확인은 기본값인 조회 전용으로 하고 **Allow approved replay and screen access**는 끈 채로 둡니다.
4. **Copy token**을 누릅니다. 서버가 켜져 있도록 창을 열어 두세요.

## 2. OpenBot Desktop에서 MCP 서버 추가하기

1. **Marketplace → Apps → Add custom**에서 URL로 연결하는 MCP 서버를 추가합니다. 전송 방식을 고를 수 있으면 **Streamable HTTP**를 선택합니다.
2. 이름은 `RPA-Sandbox`, 서버 주소는 `http://127.0.0.1:8787/mcp/default`로 입력합니다.
3. **Headers**에 헤더 이름 `Authorization`, 값은 `Bearer <토큰>`을 입력합니다. 한 줄 입력란이면 `Authorization: Bearer <토큰>` 형식으로 넣습니다. 꺾쇠까지 실제 토큰으로 바꾸고 `Bearer` 뒤에는 공백 하나를 둡니다. 토큰을 주소나 에이전트 채팅에 넣지 마세요.
4. 저장한 뒤 **연결 테스트 (Test connection)**를 누릅니다. 연결을 켜고 테스트할 로컬 에이전트가 사용할 수 있게 지정합니다.

![OpenBot Desktop의 RPA Sandbox MCP 연결 상세 화면. Mac 로컬 주소, 사용 중 상태, 연결 테스트 버튼이 보입니다.](media/openbot-local-mcp-macos.png)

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

**확인 범위:** macOS의 OpenBot Desktop 0.81.2와 RPA Sandbox Desktop 0.1.12를 사용했습니다. 이 가이드는 같은 Mac에서의 연결과 조회에 한정되며 원격 서버나 워크플로 재생을 다루지 않습니다.
