# Self-hosted Agent Sandbox

[English](README.md) · [홈서버 실측과 캡처](TAILNET-TEST.ko.md) · [데스크톱 앱 GUI 연결 가이드](DESKTOP-CONNECT.ko.md)

## Quick Start

Linux VPS에서 일반 사용자로 실행하세요. 스크립트를 먼저 파일로 저장하고 확인한 뒤 설치합니다.

```sh
curl -fsSLo rpa-sandbox-install.sh \
  https://raw.githubusercontent.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/desktop-v0.1.12/vps/quick-install.sh
bash rpa-sandbox-install.sh --help
bash rpa-sandbox-install.sh
export PATH="$HOME/.local/bin:$PATH"
rpa-sandbox status
```

기존 로고를 본뜬 ASCII 아트와 Welcome 화면이 뜹니다. `~/rpa-sandbox`에 설정(`config/`), 워크스페이스(`workspaces/`), 녹화(`recordings/`), 스킬(`skills/`), 실행 명령(`bin/`)을 나눠 설치합니다. 기존 설정과 토큰은 재설치해도 유지합니다. 기본 설치는 `systemctl --user`에 등록하고 바로 시작합니다. Tailscale 설정은 바꾸지 않습니다.

### 권한과 설치 옵션

- Python 3.11+, Bash, curl, sha256sum이 필요합니다. Debian/Ubuntu에서 기본 패키지를 설치해야 할 때만 `--install-deps`를 쓰세요. 이 옵션이 `sudo apt-get`을 호출하며, RPA 서비스는 루트로 실행하지 않습니다.
- 설치기는 일반 사용자로 `podman info` 또는 `docker info`가 되는지 확인합니다. 둘 다 실패하면 설치를 중단합니다. rootless Podman을 권장합니다. 신뢰하는 Docker 호스트에서만 `sudo usermod -aG docker "$USER"`를 사용하고, 로그아웃 후 다시 로그인하세요. Docker 그룹은 호스트 관리자급 권한을 줍니다.
- `--no-start`는 서비스 등록·시작을 생략합니다. 미리 보기에는 `--dry-run`, CPU OCR과 Robot Framework가 필요하면 호환 환경에서 첫 설치에 `--ocr paddle`을 지정하세요.
- `rpa-sandbox help`로 전체 옵션을 보고 `rpa-sandbox doctor`로 도구 목록까지 확인합니다. 로그인 없이도 재부팅 시 시작시키려면 관리자가 `sudo loginctl enable-linger "$USER"`를 별도로 설정합니다.

```sh
# --no-start로 설치한 경우
rpa-sandbox service install
systemctl --user enable --now rpa-sandbox
journalctl --user -u rpa-sandbox -n 50 --no-pager
```

## Tailscale로만 HTTPS 열기

VPS와 **실제로 MCP 요청을 보내는 앱 서버**를 같은 Tailnet에 연결합니다. 필요하면 MagicDNS와 HTTPS를 활성화하고, 비어 있는 Serve 포트를 선택하세요. 8443은 예시입니다. [Tailscale Serve 설명서](https://tailscale.com/docs/reference/tailscale-cli/serve)

```sh
tailscale serve status
sudo tailscale serve --bg --https=8443 http://127.0.0.1:8787
tailscale serve status
```

Serve가 표시한 정확한 HTTPS 주소를 게이트웨이에 등록하세요. 아래 호스트명은 예시입니다.

```sh
rpa-sandbox manage allow-origin https://vps.example-tailnet.ts.net:8443
systemctl --user restart rpa-sandbox
rpa-sandbox doctor https://vps.example-tailnet.ts.net:8443/mcp/default \
  ~/rpa-sandbox/config/default-agent.token
```

Rakazo나 OpenBot에서 원격 **Streamable HTTP**로 등록할 때 그 주소에 `/mcp/default`를 붙이고, 토큰은 비공개 인증 입력란에만 넣습니다. 실접속은 Mac 브라우저가 아니라 **각 앱 서버/컨테이너**에서 확인해야 합니다. Rakazo가 사설 주소를 거부하면 먼저 배포 소유자 권한을 확인하세요. 모든 사용자에게 영향을 주는 사설 MCP 허용 옵션은 설치기가 바꾸지 않습니다. [Rakazo 가이드](https://rakazo.com/docs/self-host-integrations/#mcp-servers) · [OpenBot 원격 MCP 예시](https://openbot.run/plugins/omnisend)

공개 Funnel은 쓰지 않습니다. 이 예제 Serve 경로를 내릴 때는 `sudo tailscale serve --https=8443 off`만 실행합니다.

## 선택: Tailnet에 가입할 수 없는 앱에서 공개 Funnel 쓰기

다른 장소라도 Tailnet에 가입할 수 있으면 **Serve를 그대로** 사용하세요. 가입할 수 없는 외부 서비스만 필요하다면 [Tailscale Funnel](https://tailscale.com/docs/features/tailscale-funnel)로 공개 HTTPS 주소를 만들 수 있습니다. **인터넷 전체에 연결 주소가 열립니다.** 아래는 별도 데이터 폴더와 토큰을 쓰는 조회 전용 공개 예시입니다. 개인 녹화, noVNC, VNC, 재생 프로필은 공개하지 마세요. Bearer 인증을 제거하지 마세요.

```sh
# Quick Start에서 받은 파일로 별도 인스턴스 설치
RPA_SKIP_PATH_LINK=1 RPA_SERVICE_NAME=rpa-sandbox-public \
  bash rpa-sandbox-install.sh --home "$HOME/rpa-sandbox-public" --port 8788
tailscale funnel status
# 10000이 비어 있는 경우에만. 기존 Serve와 같은 포트를 사용하지 않습니다.
sudo tailscale funnel --bg --https=10000 http://127.0.0.1:8788
# Funnel 출력에 표시된 실제 HTTPS origin으로 바꾸세요.
"$HOME/rpa-sandbox-public/bin/rpa-sandbox" manage allow-origin https://vps.example-tailnet.ts.net:10000
systemctl --user restart rpa-sandbox-public
```

외부에서 `https://…:10000/mcp/default`를 등록하고 이 인스턴스의 전용 토큰만 사용합니다. 토큰 없이 접속하면 인증 오류가 나야 합니다. MagicDNS·인증서와 Tailnet의 Funnel 허용 정책이 필요할 수 있습니다. 종료: `sudo tailscale funnel --https=10000 off`. 이 문서의 실제 테스트에서는 Funnel을 켜지 않았습니다.

## 여러 에이전트와 사람이 함께 쓰기

```sh
rpa-sandbox manage add-environment office-demo
rpa-sandbox manage add-token rakazo-office office-demo
rpa-sandbox manage add-token openbot-office office-demo
systemctl --user restart rpa-sandbox
```

하나의 게이트웨이에 서로 다른 토큰으로 연결합니다. 기본 환경은 도구 조회만 합니다. 전용 VNC 대상과 검증된 녹화가 준비된 환경에서만 `config/gateway.json`에 `"allow_replay": true`를 지정하세요. 별도의 VNC 설정 파일은 [예시](environment.example.json)를 참고해 권한 600으로 저장하고 `env_file`에 그 절대 경로를 넣습니다. 같은 데스크톱에 여러 별칭을 쓰기보다는 고정된 주소 하나를 사용하세요.

설치되는 [AGENTS.md](AGENTS.md)와 [스킬](skills/rpa-sandbox-vps/SKILL.md)에 화면 인계 순서가 있습니다. 외부 앱이 자동으로 읽지 않으면 해당 앱의 에이전트 지침이나 스킬로 가져오세요. 운영자가 환경별 **인증된 HTTPS noVNC 주소**를 먼저 제공합니다. 사용자가 화면을 보거나 개입하려 하면 에이전트가 입력을 멈추고 그 주소를 자기 샌드박스의 브라우저에서 열어 보여줍니다. 앱의 인계 절차를 이용하고, 사용자에게서 다시 진행해도 된다는 답을 받은 뒤에만 입력을 재개합니다.

새 RPA 스크립트가 필요하면 동일한 noVNC 환경에서 사람이 시연하고, **기존 RPA Sandbox 녹화기**로 승인된 작업공간에 저장합니다. 검토한 뒤 기존 리플레이로 실행하며, 이번 연동을 위해 MCP 도구를 늘리지 않습니다. 설치기가 noVNC 자체를 설치하거나 외부에 노출하지는 않습니다.

## 선택: MCP 주소 하나에서 에이전트별 샌드박스 쓰기

이 방식은 별도 **격리 프로필**을 사용합니다. 기존 `/mcp/default` 프로필과 데이터는 바뀌지 않습니다. VPS 패키지와 코어 MCPB가 모두 격리 모드를 지원하는 릴리즈여야 합니다. 설치기의 `--bundle-tag vX.Y.Z`에 해당 코어 릴리즈 태그를 지정하면 기존 인증 정보와 환경을 유지하면서 MCPB만 바꿀 수 있습니다. 기존 v0.5.34 MCPB는 격리 모드를 지원하지 않습니다.

서비스 계정으로 Docker와 Compose 플러그인을 쓸 수 있는 신뢰된 비공개 호스트에서 실행합니다.

```sh
rpa-sandbox manage add-isolated-environment agent-sandboxes --engine docker --limit 8
rpa-sandbox manage add-token sage agent-sandboxes
rpa-sandbox manage add-token atlas agent-sandboxes
systemctl --user restart rpa-sandbox
rpa-sandbox doctor http://127.0.0.1:8787/mcp/agent-sandboxes \
  ~/rpa-sandbox/config/sage.token
```

rootless Podman과 Compose를 쓰려면 `--engine podman`을 지정하세요. 다른 기기에서는 동일한 경로를 **비공개** HTTPS Serve 주소 뒤에 붙이고 위 가이드대로 origin을 등록합니다. 이 프로필에는 공개 Funnel을 쓰거나 컨테이너 엔진 소켓을 공개하지 마세요. 게이트웨이 인증과 샌드박스 인증은 별개입니다.

1. 에이전트마다 발급한 게이트웨이 Bearer 토큰을 MCP 연결의 비공개 입력란에 등록합니다.
2. 처음 한 번 `rpa_sandbox_create`에 에이전트 표시 이름 `agent_name`을 전달합니다. 이 이름은 표시용이며 인증에는 쓰이지 않습니다. 반환된 `sandbox_id`와 `sandbox_token`을 함께 에이전트 호스트의 보호된 자격 증명 저장소에 저장하세요. 그런 저장소가 없거나 앱이 도구 인자·결과 원문을 기록한다면 이 프로필을 쓰지 마세요. 토큰은 대화, URL, 공유 파일에 넣지 않습니다.
3. 재접속 후에도 기존 두 값을 샌드박스 도구 호출마다 전달합니다. `rpa_sandbox_status`로 확인하고, 데스크톱이 필요할 때 `rpa_sandbox_start`를 호출합니다. 다른 샌드박스의 UUID만 알거나 토큰이 맞지 않으면 거부됩니다. 올바른 쌍을 가진 사람은 그 샌드박스를 사용할 수 있으니 다른 에이전트와 공유하지 마세요.
4. 중지해도 데이터는 보존됩니다. 영구 삭제를 승인받은 경우에만 `rpa_sandbox_dispose`에 `confirm: true`를 넘깁니다. 삭제하면 기존 자격은 무효가 됩니다. HTTP 세션이 만료됐다는 이유로 새 샌드박스를 만들지 않습니다.

이 엔드포인트는 관리형 샌드박스 생성·시작·중지·삭제와 조회를 지원합니다. 화면 읽기와 리플레이가 필요할 때만 프로필 생성 시 `--allow-replay`를 추가하세요. 이 VPS 게이트웨이에서는 녹화 작성이나 임의 셸 실행을 노출하지 않습니다. 첫 데스크톱 빌드에서 시간 초과가 나면 재시도하기 전에 상태를 확인하세요. 이 격리는 애플리케이션 내 샌드박스 접근을 분리하며 호스트나 컨테이너 엔진 관리자까지 차단하는 기능은 아닙니다.
