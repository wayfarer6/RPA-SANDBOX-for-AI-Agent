# Self-hosted Agent Sandbox

[English](README.md) · [홈서버 실측과 캡처](TAILNET-TEST.ko.md) · [데스크톱 앱 GUI 연결 가이드](DESKTOP-CONNECT.ko.md)

## Quick Start

Linux VPS에서 일반 사용자로 실행하세요. 스크립트를 먼저 파일로 저장하고 확인한 뒤 설치합니다.

아래 주소는 VPS 설치 스크립트와 체크섬이 일치하는 버전으로 고정했습니다. VSIX와 MCPB는 [별도 설치 안내](../docs/quickstart.ko.md)를 따르세요.

```sh
curl -fsSLo rpa-sandbox-install.sh \
  https://raw.githubusercontent.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/v0.5.45/vps/quick-install.sh
bash rpa-sandbox-install.sh --help
bash rpa-sandbox-install.sh
export PATH="$HOME/.local/bin:$PATH"
rpa-sandbox status
```

기존 로고를 본뜬 ASCII 아트와 Welcome 화면이 뜹니다. `~/rpa-sandbox`에 설정(`config/`), 격리 프로필(`isolated/`), 스킬(`skills/`), 실행 명령(`bin/`)을 나눠 설치합니다. 신규 설치는 비공개 `/mcp/agent-sandboxes` 프로필과 게이트웨이 토큰만 준비합니다. 기본 샌드박스, 기본 워크스페이스, 고정 VNC 대상은 만들지 않습니다. 각 에이전트가 기존 MCP 도구로 자기 샌드박스를 할당하거나, 서버 소유자가 로컬 CLI에서 미리 할당할 수 있습니다. 기존 설정과 토큰은 재설치해도 유지합니다. 기본 설치는 `systemctl --user`에 등록하고 바로 시작합니다. Tailscale 설정은 바꾸지 않습니다.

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
rpa-sandbox doctor https://vps.example-tailnet.ts.net:8443/mcp/agent-sandboxes \
  ~/rpa-sandbox/config/first-agent.token
```

Rakazo나 OpenBot에서 원격 **Streamable HTTP**로 등록할 때 그 주소에 `/mcp/agent-sandboxes`를 붙이고, 토큰은 비공개 인증 입력란에만 넣습니다. 실접속은 Mac 브라우저가 아니라 **각 앱 서버/컨테이너**에서 확인해야 합니다. Rakazo가 사설 주소를 거부하면 먼저 배포 소유자 권한을 확인하세요. 모든 사용자에게 영향을 주는 사설 MCP 허용 옵션은 설치기가 바꾸지 않습니다. [Rakazo 가이드](https://rakazo.com/docs/self-host-integrations/#mcp-servers) · [OpenBot 원격 MCP 예시](https://openbot.run/plugins/omnisend)

공개 Funnel은 쓰지 않습니다. 이 예제 Serve 경로를 내릴 때는 `sudo tailscale serve --https=8443 off`만 실행합니다.

## 관리형 샌드박스는 비공개로 유지

`agent-sandboxes` 엔드포인트에는 비공개 Serve만 사용하세요. 공개 Funnel, 컨테이너 엔진 소켓 포워딩, VNC/noVNC 공개를 하지 마세요. 홈서버 검증 보고서에는 당시 주소가 남아 있으므로 새 설치는 이 문서의 주소를 사용하세요.

## 선택: 직접 설정한 개인 VNC 쓰기

```sh
rpa-sandbox manage add-environment office-demo
rpa-sandbox manage add-token rakazo-office office-demo
rpa-sandbox manage add-token openbot-office office-demo
systemctl --user restart rpa-sandbox
```

이렇게 추가한 고정 프로필은 샌드박스를 만들지 않고 기본적으로 조회만 지원합니다. 검토된 녹화를 재생하려면 전용 외부 VNC 호스트와 포트를 [예시](environment.example.json)처럼 권한 600인 파일에 명시하고, `config/gateway.json`에 `env_file` 절대 경로와 `"allow_replay": true`를 지정하세요. 암묵적인 VNC 기본 대상은 없습니다.

설치되는 [AGENTS.md](AGENTS.md)와 [스킬](skills/rpa-sandbox-vps/SKILL.md)에 화면 인계 순서가 있습니다. 외부 앱이 자동으로 읽지 않으면 해당 앱의 에이전트 지침이나 스킬로 가져오세요. 운영자가 환경별 **인증된 HTTPS noVNC 주소**를 먼저 제공합니다. 사용자가 화면을 보거나 개입하려 하면 에이전트가 입력을 멈추고 그 주소를 자기 샌드박스의 브라우저에서 열어 보여줍니다. 앱의 인계 절차를 이용하고, 사용자에게서 다시 진행해도 된다는 답을 받은 뒤에만 입력을 재개합니다.

새 RPA 스크립트가 필요하면 동일한 noVNC 환경에서 사람이 시연하고, **기존 RPA Sandbox 녹화기**로 승인된 작업공간에 저장합니다. 검토한 뒤 기존 리플레이로 실행하며, 이번 연동을 위해 MCP 도구를 늘리지 않습니다. 설치기가 noVNC 자체를 설치하거나 외부에 노출하지는 않습니다.

## MCP 주소 하나에서 에이전트별 샌드박스 쓰기

신규 설치는 **격리 프로필** `/mcp/agent-sandboxes`를 이미 준비합니다. 기존 설치를 업그레이드해도 이미 설정된 프로필(예전 `/mcp/default` 포함)과 데이터는 유지하며, 샌드박스를 자동으로 만들거나 삭제하지 않습니다. VPS 패키지와 코어 MCPB가 모두 격리 모드를 지원하는 릴리즈여야 합니다. 설치기의 `--bundle-tag vX.Y.Z`에 해당 코어 릴리즈 태그를 지정하면 기존 인증 정보와 환경을 유지하면서 MCPB만 바꿀 수 있습니다. 기존 v0.5.34 MCPB는 격리 모드를 지원하지 않습니다.

서비스 계정으로 Docker 또는 Podman과 Compose를 쓸 수 있는 신뢰된 비공개 호스트에서 실행합니다. 기존 설치에 격리 프로필이 없으면 첫 줄로 추가하고, 신규 설치는 첫 줄을 생략합니다.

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
2. 보호된 저장소에 자기 UUID·토큰이 없는 에이전트는 기존 `rpa_sandbox_start`에 `{"action":"allocate","agent_name":"Sage","sandbox_name":"Office demo"}`처럼 전달합니다. 데스크톱을 켜지 않고 UUID와 전용 토큰을 발급합니다. `sandbox_name`은 선택 사항이며 두 이름 모두 표시용입니다. 고유값이나 인증 수단이 아닙니다. 반환된 두 값은 에이전트 호스트의 보호된 자격 증명 저장소에 저장합니다. 그런 저장소가 없거나 앱이 도구 인자·결과 원문을 기록한다면 이 프로필을 쓰지 마세요. 토큰은 대화, URL, 공유 파일에 넣지 않습니다. 공유 Vault에서는 토큰을 `RPA_SANDBOX_TOKEN_<에이전트키>`, UUID를 `RPA_SANDBOX_ID_<에이전트키>`에 저장합니다(예: `RPA_SANDBOX_TOKEN_SAGE`와 `RPA_SANDBOX_ID_SAGE`). 표시 이름을 쓰지 말고 호스트나 운영자가 부여한 Vault 내 고유 키를 두 항목에 똑같이 사용하세요. 자기 항목만 읽고 쓰며, 공용 키를 사용하거나 기존 값을 덮어쓰지 마세요. 두 값 중 하나가 없거나, 값이 유효하지 않거나, 키나 소유자가 불분명하면 쓰거나 새로 할당하기 전에 운영자에게 확인하세요.
3. 재접속 후에도 기존 두 값을 샌드박스 도구 호출마다 전달합니다. `rpa_sandbox_status`로 확인하고, 데스크톱이 필요할 때 `rpa_sandbox_start`를 호출합니다. 다른 샌드박스의 UUID만 알거나 토큰이 맞지 않으면 거부됩니다. 올바른 쌍을 가진 사람은 그 샌드박스를 사용할 수 있으니 다른 에이전트와 공유하지 마세요.
4. 일반 중지는 데이터를 보존합니다. 영구 삭제를 승인받았을 때만 `rpa_sandbox_remove`에 UUID·토큰과 `{"confirm":true}`를 넘깁니다. 삭제 후 기존 자격은 무효화됩니다. HTTP 세션이 만료됐다는 이유로 새 샌드박스를 만들지 않습니다.

이 엔드포인트는 `rpa_sandbox_start`는 할당·시작, `rpa_sandbox_status`는 조회, `rpa_sandbox_stop`은 중지만 하고, 영구 폐기는 `rpa_sandbox_remove`로만 합니다. 화면 읽기와 리플레이가 필요할 때만 프로필 생성 시 `--allow-replay`를 추가하세요. 이 VPS 게이트웨이에서는 녹화 작성이나 임의 셸 실행을 노출하지 않습니다. 첫 데스크톱 빌드에서 시간 초과가 나면 재시도하기 전에 상태를 확인하세요. 이 격리는 애플리케이션 내 샌드박스 접근을 분리하며 호스트나 컨테이너 엔진 관리자까지 차단하는 기능은 아닙니다.

### 서버 계정으로 샌드박스 관리하기

게이트웨이 설정과 격리 프로필 데이터를 소유한 Linux 계정으로 실행합니다. 이 로컬 관리 명령에는 게이트웨이 HTTP Bearer가 필요하지 않으며, MCP로 기존 샌드박스 토큰을 다시 조회할 수는 없습니다.

```sh
rpa-sandbox sandbox list
rpa-sandbox sandbox create Sage --sandbox-name 'Office demo'
# 목록 또는 생성 결과의 UUID로 바꿔서 실행:
rpa-sandbox sandbox show YOUR_SANDBOX_UUID
```

결과는 JSON으로 표시됩니다. 목록과 상세에는 샌드박스 이름, 에이전트 이름, 생성 시각과 마지막 사용 시각(UTC)을 포함하며 사용한 적이 없으면 마지막 사용 시각은 비어 있습니다. `create`는 UUID를 발급하고 샌드박스 한 자리를 확보하지만 데스크톱을 켜거나 토큰을 출력하지 않습니다. 꼭 필요할 때만 비공개 터미널에서 `sandbox show YOUR_SANDBOX_UUID --include-token`으로 토큰을 보고 에이전트의 보호된 자격 증명 저장소에 바로 넣습니다. 대화, CI 로그, 이슈에는 붙여넣지 마세요. 격리 프로필이 여러 개라면 `rpa-sandbox sandbox --profile agent-sandboxes list`처럼 하위 명령 앞에 프로필을 지정합니다.

정말로 데이터를 영구 삭제할 때만 소유자 계정에서 `rpa-sandbox sandbox dispose YOUR_SANDBOX_UUID --confirm`을 실행하세요. 이 명령은 샌드박스 데이터를 지우고 자격 증명을 무효화합니다. 일시 중지는 기존 MCP `rpa_sandbox_stop`을 사용하세요.

### 에이전트 샌드박스의 GPU

기본값은 CPU입니다. 운영자가 해당 환경의 `isolated_graphics`를 `mesa` 또는 `nvidia`로 설정하면 에이전트는 기존 `rpa_sandbox_start`의 `mode`로 요청할 수 있습니다. 기존 UUID·토큰을 그대로 사용하세요. 현재 모드의 컨테이너를 먼저 정지해야 모드를 바꿀 수 있으며 모드별 컨테이너 홈은 별도입니다. `allowed_modes`는 요청할 수 있는 모드이고 장치가 실제로 가속한다는 확인은 아닙니다.

네이티브 Linux에서 Docker는 CDI의 NVIDIA GPU UUID를 사용하며, Podman도 CDI를 사용합니다. 컨테이너 엔진의 호스트가 NVIDIA CDI 장치를 찾을 수 있어야 합니다. Windows와 WSL에서는 Docker의 기존 GPU 요청 방식을 유지합니다.
