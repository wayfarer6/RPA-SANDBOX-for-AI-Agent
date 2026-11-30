# MCP 서버 하나로 에이전트마다 샌드박스 나누기

[English](isolated-sandboxes.en.md)

**격리 STDIO 모드**에서는 신뢰할 수 있는 macOS·Linux MCP 서버 하나로 여러 에이전트를 지원합니다. 각 샌드박스의 UUID, 컨테이너 워크스페이스, 녹화 폴더는 따로 유지하며, 기본 공유 샌드박스는 없습니다. 패키지의 Docker 서비스는 이 모드를 사용합니다. 데스크톱 및 MCPB의 개인 연결은 직접 지정한 전용 VNC와 녹화 폴더를 계속 사용할 수 있습니다.

## 호스트 설정

- **RPA Sandbox Desktop:** macOS와 Linux에서는 **MCP Server → Private sandboxes for agents (UUID + token)**가 기본으로 선택됩니다. STDIO는 **On this computer**, 인증이 필요한 로컬 HTTP는 **Connect by URL**을 사용하세요. 일반 프로필에서 로컬 메타데이터 폴더는 `~/.rpa-sandbox/agent-sandboxes`입니다.
- **MCPB:** 번들을 설치한 뒤 **Isolated sandbox directory (optional, macOS/Linux)**에서 새 비공개 폴더를 선택하세요. 개인 전용 VNC와 녹화 폴더를 직접 지정해 연결할 때만 이 항목을 비워 두세요.
- **압축을 푼 번들이나 데스크톱 앱 리소스:** `RPA_ISOLATED_ROOT`에 샌드박스 전용 비공개 폴더의 절대 경로를 지정하고, 기존 MCP용 Python으로 `server/server.py`를 실행하세요. 관리자는 시작 전에 `RPA_ISOLATED_ENGINE`을 `docker`(기본값) 또는 `podman`으로 설정할 수 있고, 필요하면 `RPA_ISOLATED_LIMIT`(기본 8개)을 조정할 수 있습니다. 엔진은 관리자가 선택하며 에이전트는 CPU 프로필을 사용합니다.
- **Linux 서버·컨테이너:** [Compose 설정](../integrations/rpa-mcp/container/README.ko.md#에이전트마다-샌드박스-만들기)을 사용하세요. 포트를 공개하지 않고 같은 호스트에서 STDIO 릴레이를 MCP 앱에 등록한 뒤 지정한 에이전트에게만 허용하세요.

다른 로컬 사용자가 읽을 수 없고 게스트 데스크톱에 마운트되지 않는 새 폴더를 쓰세요. 로컬 STDIO 클라이언트에서 압축을 푼 번들을 실행하는 예시입니다.

```sh
install -d -m 0700 "$HOME/rpa-sandbox/isolated"
export RPA_ISOLATED_ROOT="$HOME/rpa-sandbox/isolated"
exec /absolute/path/to/python /absolute/path/to/unpacked/bundle/server/server.py
```

## 한 번 만들고 이후에는 같은 자격으로 접속

1. 도구 목록에 `rpa_sandbox_create`가 있으면 먼저 에이전트 전용 보안 저장소를 확인합니다. 전에 만든 샌드박스가 없을 때만 `rpa_sandbox_create({"agent_name":"<표시 이름>"})`를 한 번 호출하세요. 이 호출은 워크스페이스를 만들며 데스크톱은 아직 시작하지 않습니다.
2. 응답의 **`sandbox_id`**와 **`sandbox_token`**을 에이전트 전용 보안 저장소에 함께 저장하세요. MCP는 토큰을 생성할 때 한 번만 반환합니다. 같은 머신의 OS 소유자는 명시적인 관리 명령으로 토큰을 확인할 수 있지만, MCP 클라이언트에는 그런 명령이 제공되지 않습니다. 서버가 클라이언트 이름이나 대화 ID로 소유자를 자동 판별하지는 않습니다. 채팅, 프롬프트, 터미널 기록, 스크린샷이나 Git에 토큰을 넣지 마세요. 도구 호출 인자와 결과를 MCP 호스트가 기록할 수 있으므로 에이전트 간 자격 정보를 분리하고 비공개로 관리할 수 있는 클라이언트에만 연결하세요.
3. 다음 접속에서도 그 조합을 그대로 보냅니다. 아래의 값은 자리표시자입니다.

   ```text
   rpa_sandbox_status({"sandbox_id":"<저장한 UUID>","sandbox_token":"<저장한 토큰>"})
   rpa_sandbox_start({"sandbox_id":"<저장한 UUID>","sandbox_token":"<저장한 토큰>"})
   rpa_list_workflows({"sandbox_id":"<저장한 UUID>","sandbox_token":"<저장한 토큰>"})
   ```

4. 일시 중지하려면 같은 조합을 `rpa_sandbox_stop`에 보내세요. 데이터는 남습니다. 영구 폐기를 명시적으로 승인받은 경우에만 `rpa_sandbox_dispose`에 같은 조합과 `"confirm": true`를 보냅니다. 폐기 후 이전 조합은 무효가 됩니다. 토큰을 찾지 못해도 새 샌드박스를 자동으로 만들지 말고, 먼저 보안 저장소나 관리자에게 확인하세요.

에이전트 이름은 1~80자의 표시 이름이며, 인증된 신원이나 권한을 뜻하지 않습니다.

UUID는 식별자이며 소유권을 증명하지 않습니다. 맞는 토큰이 없거나 다른 UUID의 토큰이면 요청이 거부되고, 서버는 다른 에이전트의 워크스페이스 목록을 제공하지 않습니다. 이 기능은 MCP 도구 요청과 데이터를 분리하지만 권한이 높은 서비스가 침해됐을 때까지 호스트를 보호하지는 않습니다. Docker 소켓을 연결한 MCP를 신뢰하지 않는 클라이언트에 공개하지 마세요. 격리 모드는 별도 브라우저 녹화 리스너와 공유 프로세스 환경에 저장된 자격 증명 입력을 제공하지 않습니다.

## 같은 머신의 소유자로 샌드박스 만들고 확인하기

- Mac·Linux용 **RPA Sandbox Desktop**에서 **6 Agent Sandboxes** 탭을 열면 이름을 지정해 샌드박스를 만들고, 전체 UUID를 복사하고, 필요할 때만 토큰을 표시하거나 복사할 수 있습니다. 만들기만 해서는 데스크톱이 시작되지 않으며 목록에 토큰은 표시하지 않습니다.
- 자체 운영 VPS에서는 서버를 실행하는 OS 계정에서 `rpa-sandbox sandbox list`, `rpa-sandbox sandbox create Sage`, `rpa-sandbox sandbox show YOUR_SANDBOX_UUID`를 사용하세요. 기본 출력에는 토큰이 없습니다. 꼭 필요한 경우에만 비공개 터미널에서 `--include-token`을 지정하세요. 프로필 선택과 예시는 [VPS 가이드](../vps/README.ko.md)에 있습니다.

## 선택 사항: VS Code에서 로컬 샌드박스 만들고 확인하기

MCP를 실행하는 Mac 또는 Linux의 같은 계정에서 VS Code의 RPA Sandbox 사이드바를 열고 **Agent Sandboxes → Choose Local Isolated Sandbox Directory**를 선택하세요. 기존 `RPA_ISOLATED_ROOT` 폴더를 지정합니다. 그 아래 `sandboxes` 폴더가 아닙니다. 사용자 설정의 `rpaSandbox.isolatedSandboxRoot`에 직접 넣어도 됩니다.

- **+ Create Local Agent Sandbox**에서 비밀이 아닌 표시 이름을 입력하고 Docker 또는 Podman을 선택하면 워크스페이스를 만들 수 있습니다. 데스크톱은 자동 시작하지 않습니다. 해당 에이전트에게만 전용 보안 저장소를 통해 UUID와 토큰을 전달하세요. 에이전트는 새로 만들지 말고 그 조합을 재사용합니다.
- 목록에는 표시 이름과 UUID 앞 8자가 나옵니다. 마우스를 올리면 전체 UUID가 보이고 **Copy Sandbox UUID**로 복사할 수 있습니다. 패널이 열려 있는 동안 목록이 자동 갱신됩니다.
- 행의 메뉴에서 **Copy Sandbox Token…** 또는 **Reveal Sandbox Token…**을 고른 뒤 확인을 누르세요. 토큰 확인 창은 처음에 가려져 있고 눈 버튼을 눌러야 평문이 보입니다. 화면 공유 중에는 표시하지 말고 채팅에 붙여넣지 마세요. 복사하면 클립보드 기록이나 다른 앱에서 읽을 수 있습니다.
- 이는 같은 머신의 소유자만 쓰는 관리 기능으로 원격 연결이 아닙니다. VS Code 설정과 목록에는 토큰을 저장하지 않습니다. 샌드박스 폴더의 소유자 전용 저장소는 Python 서버가 관리합니다. 이전 샌드박스에 복구 가능한 토큰이 없는 경우 기존 에이전트의 토큰을 계속 쓰거나, 새 샌드박스를 만들기 전에 관리자에게 확인하세요.
