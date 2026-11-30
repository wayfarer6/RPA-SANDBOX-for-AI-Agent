# RPA Sandbox 데스크톱 앱에서 AI 연결하기

[English](DESKTOP-CONNECT.md)

npm이나 Codex CLI 없이 시작할 수 있습니다. RPA Sandbox는 녹화와 샌드박스를 관리하고, 연결한 AI 앱은 필요한 워크플로를 찾거나 실행을 요청합니다. **어떤 AI 앱이 어디서 MCP 요청을 보내는지**에 따라 연결 방법이 달라집니다.

| 쓰는 환경 | 선택할 연결 |
| --- | --- |
| RPA Sandbox와 로컬 MCP를 지원하는 AI 앱이 같은 컴퓨터에 있음 | **로컬 연결** |
| 다른 PC의 AI 앱이나 자체 서버가 내 Tailscale 네트워크에 들어올 수 있음 | **Tailscale 원격 연결** |
| 일반 ChatGPT의 **Plugins → 사용자 지정 MCP 서버**에서 추가하고 싶음 | **아래 ChatGPT 연결 조건** 확인 |

## 1. RPA Sandbox 데스크톱 앱 준비

1. [데스크톱 설치 안내](../docs/desktop-app.ko.md)에 맞춰 RPA Sandbox 앱을 설치하고 **Welcome**을 엽니다.
2. 워크스페이스를 고르고 사용할 샌드박스에 연결합니다. **Collections**에서 승인된 예제나 기존 녹화를 골라 목록에 표시되는지 먼저 확인하세요.
3. AI 앱을 아직 연결하지 않았다면 RPA Sandbox의 **Recordings** 또는 **Web UI**에서 직접 확인할 수 있습니다.

![RPA Sandbox 데스크톱의 Welcome과 연결 탭](../docs/media/desktop-welcome.png)

## 2. 로컬 연결

이 방법은 **로컬 MCP 서버를 실행할 수 있는 AI 앱**용입니다. Tailscale은 필요하지 않습니다.

1. RPA Sandbox Welcome의 **MCP Server → Start Server**를 누릅니다.
2. **Copy MCP Client JSON**으로 연결 설정을 복사하고, 사용하는 AI 앱이 안내하는 로컬 MCP 등록 화면이나 설정에 붙여넣습니다. 앱이 MCPB 설치를 지원한다면 대신 [기존 MCPB 번들](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/tag/v0.5.34)을 설치하는 방법도 있습니다. 둘 다 설정할 필요는 없습니다.
3. 데스크톱 앱의 연결 설정을 복사하는 경로를 택했다면 테스트하는 동안 Welcome과 MCP 서버를 켜 둡니다.

기존 데스크톱 연결은 로컬 **stdio** 경로입니다. 복사한 JSON이나 MCPB 파일을 일반 ChatGPT의 원격 MCP URL 칸에 붙여넣는 방식은 아닙니다.

## 3. Tailscale 원격 연결

운영자가 [VPS 게이트웨이 Quick Start](README.ko.md)로 HTTPS MCP 주소와 조회 전용 토큰을 **한 번** 준비합니다. 일반 사용자에게는 다음 화면 작업만 필요합니다.

1. RPA Sandbox 데스크톱에서 쓰려는 녹화와 환경을 운영자에게 알려줍니다. 현재 버전에서는 VPS 게이트웨이와 데스크톱 앱의 녹화 폴더가 자동으로 동기화되지 않습니다. 필요한 녹화만 컬렉션으로 내보내 승인된 원격 환경에 가져옵니다.
2. 같은 Tailnet에 있는 **사용자 지정 Streamable HTTP MCP** 지원 앱에서 서버를 추가합니다. 운영자에게 받은 `https://…ts.net:포트/mcp/환경이름`과 그 환경의 Bearer 토큰을 사용하세요. 토큰은 앱의 비공개 인증 입력란에만 넣습니다.
3. **Test connection** 또는 도구 목록을 확인합니다. 앱이 별도 서버에서 실행된다면, 내 PC가 아니라 **그 앱 서버**가 Tailnet에 연결되어 있어야 합니다.

이 경로는 [Mac Codex 엔진에서 도구 조회까지 검증](TAILNET-TEST.ko.md)했습니다. 기존 데스크톱 앱의 **Start Server** 버튼이 자체적으로 원격 HTTPS 주소를 만드는 것은 아닙니다.

## 일반 ChatGPT 앱에서 사용자 지정 MCP를 쓰고 싶다면

ChatGPT 앱에서 같은 PC의 로컬 MCPB나 Tailnet 전용 주소를 넣는 것만으로는 연결되지 않습니다. **화면이 Mac에서 열린다고 MCP 요청도 Mac에서 나가는 건 아니기 때문입니다.** OpenAI가 지원하는 계정·워크스페이스에서 [사용자 지정 MCP](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt)를 사용할 수 있어야 하고, ChatGPT가 도달할 수 있는 공개 HTTPS 또는 지원되는 [Secure MCP Tunnel](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels)과 호환 인증 방식이 필요합니다.

OpenAI의 현재 등록 안내는 **ChatGPT 웹** 기준입니다. 독립 데스크톱 앱 화면에서는 아직 검증하지 않았습니다. 이 조건을 운영자가 마련했다면 지원되는 ChatGPT 화면에서 **Plugins → Add custom MCP server**로 들어가, 주소 또는 Tunnel과 인증을 등록하고 도구를 확인합니다. [OpenAI 등록 안내](https://developers.openai.com/api/docs/guides/custom-mcp-server)

**현재 RPA 게이트웨이는 고정 Bearer 토큰 방식이고 ChatGPT용 OAuth는 구현하거나 검증하지 않았습니다.** 따라서 일반 ChatGPT 앱에서 설치만으로 바로 연결된다고 안내하지 않습니다. 이 경로가 갖춰지면 일반 사용자는 npm이나 Codex 없이 GUI에서 연결할 수 있습니다. 검증을 위해 인증을 끄거나 개인 RPA 작업공간을 공개하지 마세요.

## 첫 테스트: 실행하지 말고 목록만 확인

연결한 AI에게 아래 한 줄을 입력합니다.

> RPA Sandbox MCP의 `rpa_list_workflows`만 실행해서 녹화 목록을 알려줘. 재생은 하지 마.

목록이 비어 있어도 도구 호출이 성공했다면 연결은 된 것입니다. 문서에 제보할 때는 **등록 화면 → 도구 목록 → 테스트 결과**를 캡처하고 토큰, 실제 호스트명, 개인 파일명을 가려주세요.
