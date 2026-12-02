# OpenBot 내장 브라우저에서 RPA Sandbox 열기

RPA Sandbox와 OpenBot을 서로 다른 환경에서 실행할 때 SSH 터널 하나로 noVNC를 연결할 수 있습니다.
MCP 연결은 기존 STDIO를 그대로 씁니다. VNC나 noVNC 포트를 인터넷에 공개하지 마세요.

1. RPA 서버에서 Docker 소켓 오버라이드를 사용하는 MCP 서비스에 `RPA_VIEWER_PORT=6080`을
   설정하고 서비스를 다시 만듭니다. 새 뷰어는 Linux 호스트의 `127.0.0.1:6080`에만 열립니다.
   같은 포트가 noVNC 웹페이지와 WebSocket을 모두 처리합니다. 이미 사용 중인 포트면 다른 값을
   선택하고 양쪽에서 동일하게 사용하세요.
2. 관리자가 OpenBot 내장 브라우저와 같은 네트워크 공간에서 다음 터널을 유지합니다.
   OpenBot이 컨테이너라면 맥 터미널이 아닌 그 컨테이너의 네트워크 공간입니다.

   ```sh
   ssh -NT -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 \
     -L 127.0.0.1:6080:127.0.0.1:6080 rpa-viewer@rpa-host
   ```

   운영 환경은 호스트 키를 미리 검증하고 전용 키에 목적지 `127.0.0.1:6080`만 허용합니다.
   대화형 셸 없이 포워딩만 허용하고, 키를 에이전트에게 전달하지 않습니다.
3. 에이전트가 자신의 UUID와 토큰으로 `rpa_sandbox_status`를 호출합니다. 실행 중인 샌드박스에서
   `open_viewer: true`를 넣으면 60초 동안 1회 사용할 수 있는 뷰어 링크가 반환됩니다. 이 링크는
   **OpenBot 내장 브라우저**에서 바로 열고 채팅에 붙여넣지 않습니다. 연결은 최대 15분 동안 유효하며
   마우스와 키보드를 조작할 수 있습니다. 사람이 조작할 때는 에이전트 입력을 멈추세요.

환경 변수를 비워두면 뷰어 옵션도 꺼집니다. 화면 조작 자체에는 뷰어가 필요하지 않습니다.
로컬 데스크톱 앱과 VS Code는 기존의 화면 열기 기능을 사용합니다.

## 선택 사항: RPA Exchange 사용하기

같은 Linux Docker 소켓 Compose 오버라이드에서 파일 패널은 기본으로 꺼져 있습니다.
운영자가 `RPA_VIEWER_FILES=1`을 설정하고 서비스를 다시 만들면 표시됩니다.
이 설정만으로는 뷰어가 열리지 않으므로 위의 `RPA_VIEWER_PORT`와 SSH 터널이 필요합니다.
파일을 주고받는 위치는 선택한 게스트의 **Home → RPA Exchange**로 한정됩니다.
보낼 때는 **Files → Upload**, 가져올 때는 **Refresh** 후 다운로드 버튼을 사용하세요.
같은 이름의 파일은 덮어쓰지 않습니다. 파일 전송을 끄려면 `RPA_VIEWER_FILES`를 해제하고
서비스를 다시 만듭니다.

같은 호스트의 STDIO 릴레이 대신 Streamable HTTP MCP로 연결하려면 [VPS 가이드](../vps/README.md)를
보세요. 어느 쪽도 VNC 포트를 인터넷에 공개할 필요가 없습니다.
