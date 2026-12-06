# Rakazo 서버와 RPA Sandbox를 STDIO로 연결하기

[English](README.md) · [Rakazo 연동 개요](../../docs/integrations/rakazo-integration.ko.md)

**이 안내는 Docker Compose로 Rakazo를 자체 호스팅하는 관리자용입니다.** Rakazo 앱이 어느 컴퓨터에서 열려 있든, 실제 STDIO 명령은 **Rakazo 서버의 API와 워커 컨테이너 안에서** 실행됩니다. 따라서 RPA도 같은 Linux 호스트에 올리는 이 예에서는 Mac, Tailscale, HTTPS 주소, Bearer 토큰이 필요 없습니다. Rakazo Cloud에는 아래 설정을 적용할 수 없습니다.

```text
Rakazo API·워커 → 허용된 전용 STDIO 실행 명령 → Unix 소켓 → RPA Sandbox
```

게시된 [RPA MCP 컨테이너](../../integrations/rpa-mcp/container/README.ko.md)를 쓰는 경우 해당 Compose로 시작하고 아래 번들 다운로드와 이미지 빌드를 건너뛴 뒤 3단계부터 이어가세요.

## 1. 전용 테스트 폴더 준비

이 예제 폴더 전체를 서버의 별도 디렉터리로 복사하세요. 기존 Rakazo 설치 폴더와 개발용 녹화 폴더는 덮어쓰지 않습니다. Docker·Compose, curl, Python 3, sha256sum과 인증된 Rakazo 관리자 계정이 필요합니다.

1. Rakazo 디렉터리에서 `docker compose exec -T api id`와 `docker compose exec -T worker id`로 두 컨테이너가 사용하는 UID/GID를 확인합니다. 배포에서 여러 Compose 파일을 쓰면 평소 쓰는 동일한 `-f` 목록이나 래퍼를 사용하세요.
2. 아래 기본 예시는 두 컨테이너가 모두 `1000:1000`을 사용합니다. 다른 배포라면 **전용 데이터 폴더와 소켓 소유권**부터 맞추고 `RPA_STDIO_UID`, `RPA_STDIO_GID`를 지정하세요. 접근이 막혀도 소켓을 모든 사용자에게 열지 마세요.
3. 예제 폴더에서 다음을 실행합니다. 아래 명령은 고정 릴리스의 번들을 받아 GitHub가 게시한 SHA-256과 비교합니다.

```sh
mkdir -p bundle ipc recordings workspaces/default
chmod 0755 setup/rpa-mcp-relay
repo=wayfarer6/RPA-SANDBOX-for-AI-Agent
tag=v0.5.46
curl -fsSL "https://api.github.com/repos/$repo/releases/tags/$tag" -o release.json
curl -fsSL "https://github.com/$repo/releases/download/$tag/rpa-sandbox.mcpb" -o rpa-sandbox.mcpb
sha=$(python3 -c 'import json; print(next(a["digest"] for a in json.load(open("release.json"))["assets"] if a["name"] == "rpa-sandbox.mcpb").removeprefix("sha256:"))')
test "${#sha}" -eq 64 && printf '%s  %s\n' "$sha" rpa-sandbox.mcpb | sha256sum -c - &&
  python3 -m zipfile -e rpa-sandbox.mcpb bundle
```

`rpa-sandbox.mcpb: OK`가 나오지 않으면 다음 단계로 넘어가지 마세요.

## 2. 소켓을 제공할 RPA 컨테이너 시작

```sh
curl -fsSL "https://raw.githubusercontent.com/$repo/$tag/requirements.txt" -o requirements.txt
docker build -t local/rpa-stdio-demo:bookworm .
docker compose -p rpa-stdio-demo -f compose.rpa-stdio.yml up -d
test -S ipc/rpa.sock && echo 'RPA socket ready'
```

예제는 외부 네트워크와 공개 포트를 끕니다. 빈 테스트 워크스페이스에서 목록만 확인하세요. 이 번들이 광고하는 도구 중에는 재생 도구도 있지만, 이 예제는 VNC를 연결하지 않으며 도구를 읽기 전용으로 필터링하는 구성이 아닙니다.

## 3. Rakazo API와 워커 양쪽에 같은 설정 적용

예제 폴더의 절대 경로를 `RPA_STDIO_ROOT`로 지정합니다. **Rakazo의 기존 Compose 파일 뒤에** [STDIO 오버라이드](rakazo.stdio.override.yml)를 추가하세요. 그 파일이 하는 일은 세 가지입니다.

- API와 워커 모두에 `MCP_STDIO_ENABLED=true`를 설정합니다.
- `MCP_STDIO_ALLOWED_COMMANDS`에는 전용 명령 `/rpa-bridge/rpa-mcp-relay`를 허용합니다. 기존에 필요한 허용 명령이 있다면 삭제하지 말고 기존 목록에 이 항목만 추가하세요. 일반 셸·인터프리터는 추가하지 마세요.
- `setup`과 `ipc`를 두 컨테이너에 읽기 전용으로 마운트합니다. Docker 소켓은 마운트하지 않습니다.

아래 예는 Rakazo의 기존 파일이 `docker-compose.images.yml`, `docker-compose.override.yml` 두 개인 배포입니다. 실제 파일명이 다르면 이름을 바꾸되 기존 파일과 `.env`는 유지하세요. **`up`은 API와 워커를 잠깐 재생성**하므로 진행 중인 작업이 없을 때 실행합니다.

```sh
export RPA_STDIO_ROOT=/absolute/path/to/rakazo-stdio
cd /absolute/path/to/rakazo-container
dc() {
  docker compose --env-file .env \
    -f docker-compose.images.yml -f docker-compose.override.yml \
    -f "$RPA_STDIO_ROOT/rakazo.stdio.override.yml" "$@"
}
dc config --quiet &&
  dc up -d --no-deps api worker
dc exec -T api node /rpa-bridge/check.js
dc exec -T worker node /rpa-bridge/check.js
```

두 출력 모두 `initialize: OK`, `tools/list: OK`, `rpa_list_workflows: OK`가 기대 결과입니다. 빈 목록도 성공입니다.

![홈서버에서 실제 기록한 STDIO 검증 터미널 출력](homeserver-stdio.png)

[텍스트로 보기](homeserver-stdio.txt). 위 이미지는 실제 홈서버 출력을 이미지로 옮긴 것입니다. 공개 v0.5.34 MCPB의 체크섬을 검증했고, 운영 Rakazo와 같은 이미지로 띄운 **일회용 API·워커 테스트 컨테이너**에서 각각 도구 29개를 조회하고 `rpa_list_workflows`를 한 번 호출했습니다. 운영 API·워커는 교체하지 않았고 테스트 설치본을 제거했습니다. **Rakazo 계정 등록이나 봇 채팅은 이번 검증 대상이 아니었습니다.**

## 4. Rakazo 화면에서 등록하고 확인

검증된 Rakazo 관리자 계정으로 **앱 연결 → MCP 서버 관리 → 서버 추가 → STDIO**를 열고, 명령에 `/rpa-bridge/rpa-mcp-relay`를 입력합니다. 인수와 환경 변수는 비웁니다. **연결 테스트** 후 전용 테스트 봇에만 연결하고, 새 채팅에서 “RPA Sandbox MCP의 `rpa_list_workflows`만 호출해. 워크플로는 실행하지 마.”라고 요청하세요. 도구 실행 기록에서 성공을 확인합니다. [Rakazo 공식 STDIO 문서](https://rakazo.com/docs/self-host-integrations/#mcp-servers)

| 증상 | 확인할 곳 |
| --- | --- |
| STDIO 옵션이 보이지 않음 | 관리자 이메일이 검증됐는지, 서버에서 STDIO를 활성화했는지 확인합니다. |
| 실행 명령이 허용되지 않음 | 마운트 경로와 허용 목록의 절대 경로가 API·워커 모두에서 같은지 확인합니다. |
| `ENOENT` 또는 `EACCES` | RPA가 만든 소켓 존재 여부, 마운트, UID/GID, 실행 권한을 확인합니다. |
| 연결 테스트는 통과하지만 봇에서 안 됨 | 워커에서 `check.js`를 실행하고, 연결이 해당 Space와 봇에 할당됐는지 확인합니다. |

**원복:** Rakazo에서 테스트 MCP를 제거하거나 끕니다. 평소 쓰던 Compose 명령으로 **이 오버라이드 없이** API·워커만 다시 생성한 다음, 예제 폴더에서 `docker compose -p rpa-stdio-demo -f compose.rpa-stdio.yml down`을 실행합니다. 다른 서비스나 볼륨에는 손대지 않습니다.
