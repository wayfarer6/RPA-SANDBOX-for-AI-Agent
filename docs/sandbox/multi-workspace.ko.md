# 여러 에이전트와 workspace

VSIX와 데스크탑 앱은 공통 MCP 서버에 연결합니다. 서버는 연결마다 허용된 workspace 목록과 기본 선택을 보관하고 요청을 해당 workspace의 워커로 전달합니다. 각 워커는 녹화·재생·컨테이너를 담당하며 OCR 추론은 공유 서비스 한 곳으로 전달합니다.

```mermaid
flowchart LR
    A[에이전트 A] --> M[공통 MCP 서버]
    B[에이전트 B] --> M
    V[VS Code] --> M
    D[데스크탑 앱] --> M
    M --> WA[Workspace A 워커]
    M --> WB[Workspace B 워커]
    WA --> CA[컨테이너 A]
    WB --> CB[컨테이너 B]
    WA --> O[공유 OCR 서비스]
    WB --> O
```

개인 워크스페이스 모드 안내입니다. UUID·토큰 방식은 [격리 샌드박스 가이드](isolated-sandboxes.ko.md)를 보세요.

## VS Code에서 작업 폴더 등록

1. **Sandboxes → Workspace Connections**를 열고 **Add Workspace Folder**에서 작업 폴더를 추가합니다.
2. **Workspace Connections**에서 폴더별 **Select workspace**, **Set up environment**, **Start container**를 사용합니다.
3. MCP 정의는 창당 하나입니다. 연결 시 열린 폴더 전체를 등록합니다. 폴더나 연결 설정을 바꾸면 MCP를 다시 연결하세요.
4. UI에서 선택한 폴더는 설정·컨테이너 버튼의 대상입니다. 이미 연결된 에이전트의 기본 workspace를 변경하지 않습니다.

![이전 VS Code 다중 워크스페이스 화면](../media/vscode/vscode-multi-workspace.png)

## MCP 에이전트

- `rpa_workspace_list`: 현재 연결에 허용된 workspace ID 확인.
- `rpa_workspace_attach`: 해당 연결의 기본 workspace 선택.
- 기존 도구에 `workspace_id` 지정: 연결을 공유하는 서브에이전트는 요청마다 명시하면 선택 변경의 영향을 받지 않습니다.
- `rpa_workspace_status`: workspace 워커 및 공통 OCR 프로세스 상태 확인.
- `rpa_workspace_create`: 호스트가 지정한 `RPA_WORKSPACE_ROOT` 아래에 새 작업 폴더 생성. 루트 미지정 시 초기 workspace의 `agents/` 아래에 생성합니다. 기존 미등록 폴더는 가져오지 않습니다.
- `rpa_workspace_detach`: 기본 선택만 해제합니다. 다른 에이전트나 컨테이너는 중지하지 않습니다.

새로 생성한 폴더를 이후 연결에서도 쓰려면 VS Code/데스크탑 목록 또는 호스트 catalog에 등록하세요. 다른 연결이 생성한 workspace를 자동으로 볼 수는 없습니다.

호스트는 `RPA_WORKSPACES`에 `[{"path":"/absolute/a","recordings":"/absolute/a/recordings","python":"/path/to/python","env":{"RPA_VNC_HOST":"127.0.0.1","RPA_VNC_PORT":"5900"}}]` 형식의 JSON 배열을 전달할 수 있습니다. 인증 정보와 runtime input은 각 항목의 env에 따로 전달하고 응답/문서에는 값을 기록하지 않습니다. 기존 `RPA_WORKSPACE`와 `RPA_RECORDINGS_DIR` 설정도 단일 workspace로 사용할 수 있습니다.

## 데스크탑 Welcome

**Settings & Diagnostics → General → Workspace folder → Browse…**로 작업 폴더를 등록하고 위쪽 목록에서 전환합니다. 개인 모드에서는 **Agent Connection → On this computer**의 로컬 stdio 서버 하나가 등록된 폴더들을 제공하므로 폴더별 서버 포트를 만들 필요가 없습니다. 서버가 실행 중이어도 workspace를 전환할 수 있으며, 열린 로컬 recorder는 먼저 닫아야 합니다. 새 폴더를 등록한 뒤 에이전트를 다시 연결하면 갱신된 목록을 받습니다.

![이전 데스크톱 워크스페이스 선택 화면](../media/desktop/desktop-multi-workspace.png)

![이전 데스크톱 공통 MCP 서버 상태](../media/desktop/desktop-shared-mcp.png)

## 실행 규칙 및 검증

두 개의 독립 MCP 클라이언트가 같은 서버에 연결하여 서로 다른 컨테이너에서 실제 RPA를 동시에 실행한 화면입니다. 왼쪽은 Apple, 오른쪽은 Orange 검색입니다. 캡처 시 두 재생 프로세스가 동시에 실행 중이었고, 이후 모두 성공했습니다.

![여러 에이전트의 실제 동시 실행](../media/multiview/multi-agent-running.png)

![두 에이전트 실행 성공](../media/multiview/multi-agent-completed.png)


서로 다른 workspace는 병렬로 재생합니다. 같은 workspace의 요청은 직렬 처리하며, 녹화 소유자가 있는 동안 다른 연결의 재생은 거부합니다. 컨테이너 변경도 workspace별 잠금으로 보호합니다. OCR은 코드/장치 설정이 같은 클라이언트끼리 공유하며, 언어와 장치별 모델을 한 프로세스에 캐시합니다. OCR 추론 자체는 순차 처리합니다.

Linux 검증에서 두 Docker 컨테이너의 Search Apple / Search Orange 스크립트가 약 20.94초 겹쳐 실행되어 모두 exit 0을 반환했습니다. Paddle 라이브러리는 OCR 서비스에만 로드되었고 MCP 서버와 workspace 워커에는 로드되지 않았습니다. A 녹화 중 A의 다른 연결은 재생이 차단되고 B의 재생은 성공했습니다.
