# RPA Sandbox 데스크톱 앱에서 AI 연결하기

[English](DESKTOP-CONNECT.md)

npm이나 Codex CLI 없이 시작할 수 있습니다. RPA Sandbox는 녹화와 샌드박스를 관리하고, 연결한 AI 앱은 필요한 워크플로를 찾거나 실행을 요청합니다. 기본값은 기존 **로컬 stdio**입니다. 다른 기기에서 연결할 때만 **Tailscale 전용 HTTPS**를 선택하세요. 두 방식 중 하나만 설정하면 됩니다.

| 쓰는 환경 | 선택할 연결 |
| --- | --- |
| RPA Sandbox와 로컬 MCP를 지원하는 AI 앱이 같은 컴퓨터에 있음 | **로컬 연결 (stdio, 기본)** |
| 다른 PC의 AI 앱이나 자체 서버가 내 Tailscale 네트워크에 들어올 수 있음 | **Tailscale 원격 연결 (Streamable HTTP, 선택)** |

## 1. RPA Sandbox 데스크톱 앱 준비

1. [데스크톱 설치 안내](../docs/desktop-app.ko.md)에 맞춰 RPA Sandbox 앱을 설치하고 **Welcome**을 엽니다.
2. 워크스페이스를 고르고 사용할 샌드박스에 연결합니다. **Workflows**에서 승인된 예제나 기존 녹화를 골라 목록에 표시되는지 먼저 확인하세요.
3. AI 앱을 아직 연결하지 않았다면 RPA Sandbox의 **Recordings** 또는 **Web UI**에서 직접 확인할 수 있습니다.

![RPA Sandbox 데스크톱의 Welcome과 연결 탭](../docs/media/desktop/desktop-welcome.png)

## 2. 로컬 연결: stdio (기본)

이 방법은 **로컬 MCP 서버를 실행할 수 있는 AI 앱**용입니다. Tailscale은 필요하지 않습니다.

1. RPA Sandbox Welcome의 **MCP Server → Start Server**를 누릅니다.
2. **Copy MCP Client JSON**으로 연결 설정을 복사하고, 사용하는 AI 앱이 안내하는 로컬 MCP 등록 화면이나 설정에 붙여넣습니다. 앱이 MCPB 설치를 지원한다면 대신 [MCPB 0.1.48 번들](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/tag/v0.5.46)을 설치하는 방법도 있습니다. 둘 다 설정할 필요는 없습니다.
3. 데스크톱 앱의 연결 설정을 복사하는 경로를 택했다면 테스트하는 동안 Welcome과 MCP 서버를 켜 둡니다.

기존 데스크톱 연결은 로컬 **stdio** 경로입니다. 서버 URL이나 토큰이 필요 없고 네트워크에 포트를 열지 않습니다.

## 3. Tailscale 원격 연결: Streamable HTTP (선택)

HTTP 주소를 요구하는 앱이라면 macOS·Linux에서 **MCP Server → Connect by URL → Start HTTP**를 누릅니다. **Check locally**로 도구 조회를 확인하고, **Copy URL**과 **Copy token**으로 연결 정보를 각각 복사합니다. 기본값은 조회 전용이며 서버는 이 컴퓨터에서만 수신합니다. 토큰은 HTTP를 다시 시작할 때 바뀝니다.

![Mac에서 실제 HTTP 도구 7개를 확인한 RPA Sandbox 설정 화면](media/desktop-http-mac.png)

이 화면은 Mac에서 실행한 개발 버전입니다. 인증 없는 요청은 거부됐고, 도구 7개가 조회됐으며 녹화는 실행하지 않았습니다. 연결하는 AI 앱도 이 로컬 주소에 도달할 수 있어야 하고 Bearer 인증을 지원해야 합니다.

같은 컴퓨터 밖에서 접속할 때만 Tailscale을 사용하세요. 데스크톱 앱에서 해당 포트를 **Tailscale Serve**로 포워딩하고, 표시된 정확한 HTTPS origin을 **Tailscale HTTPS address** 칸에 넣은 뒤 HTTP를 다시 시작합니다. 서버에 계속 띄워 놓고 싶거나 Windows에서 원격 게이트웨이가 필요하면 별도의 [VPS 게이트웨이](README.ko.md)를 사용합니다.

1. RPA Sandbox 데스크톱에서 쓰려는 녹화와 환경을 운영자에게 알려줍니다. 현재 버전에서는 VPS 게이트웨이와 데스크톱 앱의 녹화 폴더가 자동으로 동기화되지 않습니다. 필요한 녹화만 컬렉션으로 내보내 승인된 원격 환경에 가져옵니다.
2. 같은 Tailnet에 있는 **사용자 지정 Streamable HTTP MCP** 지원 앱에서 서버를 추가합니다. 운영자에게 받은 `https://호스트명.테일넷.ts.net:8443/mcp/default`과 그 환경의 Bearer 토큰을 사용하세요. 토큰은 앱의 비공개 인증 입력란에만 넣습니다.
3. **Test connection** 또는 도구 목록을 확인합니다. 앱이 별도 서버에서 실행된다면, 내 PC가 아니라 **그 앱 서버**가 Tailnet에 연결되어 있어야 합니다.

이 경로는 [Mac Codex 엔진에서 도구 조회까지 검증](TAILNET-TEST.ko.md)했습니다. **Start HTTP**만으로 원격 주소가 만들어지지는 않습니다. Tailscale Serve 설정은 별도이며, 이 Mac GUI 캡처는 로컬 조회 검증입니다.

## 첫 테스트: 실행하지 말고 목록만 확인

연결한 AI에게 아래 한 줄을 입력합니다.

> RPA Sandbox MCP의 `rpa_list_workflows`만 실행해서 녹화 목록을 알려줘. 재생은 하지 마.

목록이 비어 있어도 도구 호출이 성공했다면 연결은 된 것입니다. 문서에 제보할 때는 **등록 화면 → 도구 목록 → 테스트 결과**를 캡처하고 토큰, 실제 호스트명, 개인 파일명을 가려주세요.

**검증 범위:** Mac 로컬 HTTP 및 홈서버의 비공개 Tailscale HTTPS에서 인증 후 도구 목록을 확인했습니다. Rakazo·ChatGPT 앱에서의 등록 및 도구 호출은 아직 검증하지 않았습니다.
