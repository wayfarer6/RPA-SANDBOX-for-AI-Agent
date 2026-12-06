# RPA Sandbox MCP 컨테이너 (Linux)

[English](README.md) · [Rakazo STDIO 설정](../../../examples/rakazo-stdio/README.ko.md)

이 이미지는 RPA MCP 서버와 Docker CLI를 포함합니다. 별도 Docker 데몬이나 HTTP 서버를 띄우지 않습니다. 기본 설정은 같은 호스트에서 신뢰할 수 있는 STDIO 릴레이가 접근하는 전용 Unix 소켓(권한 `0600`)만 엽니다. 네트워크, 공개 포트, Docker 소켓은 사용하지 않습니다. 공유 기본 샌드박스는 없습니다. 에이전트는 보호된 도구를 호출할 때마다 자기 샌드박스 UUID와 토큰을 사용합니다. 기존 시작 도구에서 할당하거나 같은 머신의 소유자에게 지정받을 수 있습니다. 기본 설정에서는 개별 워크스페이스의 메타데이터를 관리할 수 있지만 데스크톱을 시작하거나 접속할 수는 없습니다. 읽기 전용 설정은 아닙니다.

## 패키지로 시작하기

Linux에서 Docker와 Compose v2 이상이 필요합니다. 패키지 워크플로가 빌드하고 검증하는 아키텍처는 **linux/amd64**입니다. 저장소 루트에서 실행하세요. Rakazo를 연동하려면 아래처럼 릴레이 스크립트도 설치 경로에 복사합니다.

```sh
export RPA_STDIO_ROOT="$HOME/rpa-sandbox"
export RPA_STDIO_UID="$(id -u)" RPA_STDIO_GID="$(id -g)"
install -d -m 0700 "$RPA_STDIO_ROOT" "$RPA_STDIO_ROOT/ipc" "$RPA_STDIO_ROOT/workspaces/isolated"
cp -a examples/rakazo-stdio/setup "$RPA_STDIO_ROOT/"
docker compose -p rpa-mcp -f integrations/rpa-mcp/container/compose.yml pull
docker compose -p rpa-mcp -f integrations/rpa-mcp/container/compose.yml up -d
docker compose -p rpa-mcp -f integrations/rpa-mcp/container/compose.yml ps
```

기본 이미지는 `ghcr.io/wayfarer6/rpa-sandbox-mcp:main`입니다. 같은 버전을 유지하려면 `RPA_MCP_IMAGE`에 공개된 `sha-<커밋>` 태그나 다이제스트를 지정하세요. Rakazo를 연결할 때는 API와 worker가 MCP 서버와 같은 숫자 UID를 사용해야 합니다. 두 컨테이너에는 MCP의 `ipc/`와 릴레이 `setup/`만 마운트하세요. 등록할 명령과 허용 목록, 확인 방법은 [Rakazo 안내](../../../examples/rakazo-stdio/README.ko.md)를 참고하세요. Rakazo나 OpenBot에 Docker 소켓을 마운트하지 마세요. 이 Unix 소켓은 Streamable HTTP 전용 클라이언트에 넣는 URL이 아닙니다.

## 에이전트마다 샌드박스 만들기

에이전트가 `rpa_sandbox_start({"action":"allocate","agent_name":"Sage"})`를 호출하면 데스크톱을 시작하지 않고 워크스페이스만 할당합니다. 응답의 UUID와 토큰은 보안 저장소에 넣으세요. 같은 머신의 소유자는 아래 명령으로 직접 할당할 수도 있습니다. 이 명령은 토큰을 출력하지 않습니다.

```sh
docker compose -p rpa-mcp -f integrations/rpa-mcp/container/compose.yml exec -T mcp \
  python3 /bundle/server/isolated.py --root "$RPA_STDIO_ROOT/workspaces/isolated" create -- "Sage"
```

필요한 경우에만 같은 명령의 마지막 부분을 `show UUID --include-token`으로 바꿔 비공개 콘솔에서 토큰을 확인하세요. UUID와 토큰은 해당 에이전트의 보안 저장소에 넣습니다. 다른 샌드박스의 토큰으로는 접근할 수 없습니다. 에이전트는 `rpa_sandbox_remove`에 UUID·토큰과 `confirm: true`를 보내 영구 폐기할 수 있습니다. 소유자는 `dispose UUID --confirm`으로도 처리할 수 있습니다. 일반 `rpa_sandbox_stop`으로는 데이터가 지워지지 않습니다. 데이터는 `$RPA_STDIO_ROOT/workspaces/isolated`에 남으며, 기본 한도 8개를 `RPA_ISOLATED_LIMIT`에서 변경할 수 있습니다. 기존 공유 워크스페이스나 녹화 폴더를 마운트하거나 이전·삭제하지 않습니다.

[설정·재접속·폐기 안내](../../../docs/sandbox/isolated-sandboxes.ko.md)를 참고하세요.

## 선택 사항: 호스트 Docker로 데스크톱 실행

**root 권한으로 실행되는 Docker 소켓을 마운트하면 MCP 컨테이너는 사실상 호스트 root에 준하는 권한을 얻습니다.** 읽기 전용 파일 시스템이나 컨테이너 권한 제한으로는 Docker 데몬에 보낼 명령을 제한할 수 없습니다. 전용 Linux 머신 또는 VM에서 신뢰할 수 있는 클라이언트만 연결하세요. 공개 커넥터나 신뢰하지 않는 에이전트에 이 설정을 제공하지 마세요. 이 옵션은 호스트 루프백의 VNC에 접근하려고 Linux 호스트 네트워크를 사용하지만 MCP 포트는 여전히 열지 않습니다. 격리된 워크스페이스의 메타데이터만 관리하려면 기본 설정을 사용하세요.

```sh
export RPA_DOCKER_SOCKET=/var/run/docker.sock
test -S "$RPA_DOCKER_SOCKET"
export RPA_DOCKER_GID="$(stat -c '%g' "$RPA_DOCKER_SOCKET")"
dc() {
  docker compose -p rpa-mcp \
    -f integrations/rpa-mcp/container/compose.yml \
    -f integrations/rpa-mcp/container/compose.docker-socket.yml "$@"
}
dc config --quiet && dc up -d
dc exec -T mcp docker info --format '{{.ServerVersion}}'
dc exec -T mcp docker compose version
```

호스트와 MCP 컨테이너의 워크스페이스 절대경로가 같아야 호스트 Docker가 옆에 띄우는 데스크톱 컨테이너도 같은 데이터를 마운트할 수 있습니다. 신뢰하는 클라이언트에서 `rpa_sandbox_start`에 샌드박스 UUID와 토큰을 전달하세요. 같은 조합을 `rpa_sandbox_status`에 넣어 상태를 확인할 수 있습니다. 첫 실행은 데스크톱 의존성을 내려받느라 오래 걸릴 수 있습니다. 기본 MCP 연결 테스트는 OCR까지 검증하지 않으며, OCR 모델은 처음에 내려받아야 할 수 있습니다.

이 설정을 되돌리려면 먼저 `rpa_sandbox_stop`으로 데스크톱을 멈춘 후 소켓용 파일을 빼고 기본 Compose의 `up -d`를 실행하세요. MCP 컨테이너까지 끄려면 기본 Compose의 `down`을 실행하면 됩니다. 어느 쪽도 녹화 파일이나 워크스페이스를 지우지 않습니다.


## 소스에서 빌드 및 검증

```sh
bash integrations/rpa-mcp/container/smoke.sh
```

기본 설정에 네트워크, 공개 포트, Docker 소켓, 공유 워크스페이스가 없는지 검사합니다. Unix 소켓을 통해 MCP 초기화, 도구 탐색, 스킬 문서 읽기, 소유자와 에이전트의 할당·폐기, 일시 중지 후 데이터 보존, 다른 샌드박스의 토큰 거부, 재시작 후 재접속을 검사합니다. 데스크톱 시작이나 워크플로 실행은 하지 않습니다. 관리자는 `main`의 **RPA MCP container** 워크플로에서 **publish**를 켜 검증 후 이미지를 GitHub Packages에 게시할 수 있습니다. 최초 등록 시 익명으로 내려받을 수 있는지 GitHub Packages에서 확인하세요.
