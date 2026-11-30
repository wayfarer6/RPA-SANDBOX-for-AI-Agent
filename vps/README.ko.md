# Self-hosted Agent Sandbox

[English](README.md)

## Quick Start

Linux VPS에서 일반 사용자로 실행하세요. 스크립트를 먼저 파일로 저장하고 확인한 뒤 설치합니다.

```sh
curl -fsSLo rpa-sandbox-install.sh \
  https://raw.githubusercontent.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/rpa-sandbox-for-vps/vps/quick-install.sh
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
