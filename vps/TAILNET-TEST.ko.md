# Self-hosted Agent Sandbox: 홈서버 Tailscale 실측

[English](TAILNET-TEST.md) · [전체 터미널 기록](TAILNET-TEST-TRANSCRIPT.txt)

![실제 터미널 출력에서 재구성한 Serve, MCP 확인과 인증 확인](media/tailnet-serve-verification.png)

공개 기록의 호스트명과 계정명은 예시로 바꿨습니다. 토큰 값은 캡처하지 않았습니다.

1. [Quick Start](README.ko.md#quick-start)로 Linux 서버에 설치했습니다. 체크섬이 맞았고 `systemctl --user` 서비스가 시작됐습니다. 게이트웨이는 `127.0.0.1:8787`에서만 수신했고 기본 프로필은 조회 전용이었습니다.
2. 기존 Serve 경로와 포트 충돌이 없는 것을 확인하고 `sudo tailscale serve --bg --https=8443 http://127.0.0.1:8787`을 실행했습니다. Serve에 출력된 HTTPS origin은 `rpa-sandbox manage allow-origin`으로 등록한 뒤 서비스를 재시작했습니다. [Serve 공식 가이드](https://tailscale.com/docs/reference/tailscale-cli/serve)
3. 같은 Tailnet의 별도 Mac에서 타당한 TLS 인증서와 비인증 HTTP 401을 확인했습니다. 읽기 전용 토큰을 써서 `initialize` 및 `tools/list`까지 실행하니 도구 7개가 나왔습니다. 녹화를 실행하지는 않았습니다.
4. 같은 Mac의 Codex 앱 서버에도 임시 설정으로 사용자 지정 MCP를 등록했습니다. Codex가 도구 7개를 조회했으며 녹화는 실행하지 않았습니다. 현재 ChatGPT 대화의 앱 설정에는 등록하지 않았습니다.

예제 검사 명령. 실제 호스트명·포트와 권한이 600인 토큰 파일 경로로 바꾸세요.

```sh
tailscale serve status
curl -sS -o /dev/null -w 'HTTP %{http_code}; TLS %{ssl_verify_result}\n' \
  https://vps.example-tailnet.ts.net:8443/mcp/default
rpa-sandbox doctor https://vps.example-tailnet.ts.net:8443/mcp/default \
  "$HOME/rpa-sandbox/config/default-agent.token"
```

Rakazo 앱 등록, 정지 중인 OpenBot의 연결, noVNC 화면 인계는 아직 검증하지 않았습니다. [외부에서 공개 접속하는 Funnel 절차](README.ko.md)는 선택 사항이며, 이 테스트에서는 켜지 않았습니다.
