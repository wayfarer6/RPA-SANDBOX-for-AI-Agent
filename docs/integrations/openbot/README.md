# OpenBot with a local RPA Sandbox server

**[OpenBot 전용 녹화 에이전트 / Dedicated recorder](../../../integrations/openbot-recorder/README.md)** · For automatic handling of “내가 만들께”, install and select the dedicated ACP agent. For general AI workflows use the MCP setup below. You can use either independently.

Use this personal workspace on Linux or macOS. Install on the machine that runs the OpenBot agent. Python 3.12 and Git are sufficient for the discovery check. For token-based isolation use the [desktop guide](openbot-local.en.md) instead. This launcher runs with your OS permissions and can expose replay, screen and container controls. Only connect trusted agents.

| 목적 · Goal | 방식 · Connection |
| --- | --- |
| 직접 시연 · Manual recording | [전용 ACP 에이전트 / Dedicated recorder](../../../integrations/openbot-recorder/README.md) |
| 로컬 작업 조회 및 재생 · Local workflow tools | MCP over stdio · 아래 설치 절차 / Steps below |
| 데스크톱 앱 연결 · Desktop app over HTTP | [한국어](openbot-local.ko.md) · [English](openbot-local.en.md) |
| 에이전트별 격리 · Private sandboxes | [한국어](../../sandbox/isolated-sandboxes.ko.md) · [English](../../sandbox/isolated-sandboxes.en.md) |

## Install and verify before connecting

From a reviewed checkout, run the following in the repository root.

```sh
sh integrations/rpa-mcp/install-openbot.sh
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"rpa_list_workflows","arguments":{}}}' | ~/.local/bin/rpa-sandbox-mcp
```

Expect `isError: false` and an empty workflows list for a new installation. No desktop, Docker service or model is required for this check. The installer copies the server into a version-specific directory under ~/.local/share/rpa-sandbox and refuses to replace an existing launcher.

## Connect

1. In OpenBot, open Marketplace → Apps. If RPA Sandbox is listed, connect it. Otherwise add a custom stdio server named `rpa_sandbox`. Use the absolute path printed by the installer as the command. Leave arguments and credentials empty.
2. Test the connection and restrict access to the intended agent. Ask it to call only `rpa_list_workflows` and report the count. Check the tool trace before trusting the answer.
3. For existing recordings, set RPA_RECORDINGS_DIR in the server environment to an absolute, trusted recordings directory. The default is ~/.local/share/rpa-sandbox/recordings. Review recorded code and the VNC target before authorizing replay. See the [recorder guide](../../guide.en.md) for setup.

If the command is missing, check the host user, executable bit and Python PATH. To upgrade, disconnect the app, move the old launcher aside, repeat installation and retest. To uninstall, disconnect the app and remove only the installed launcher and the server directory it names. Keep recordings.

## 한국어 빠른 확인

OpenBot 에이전트가 실행되는 컴퓨터에서 위 설치 명령을 실행하세요. 앱 목록에 없으면 사용자 지정 stdio 서버를 추가하고 설치 결과에 나온 절대 경로를 입력하세요. 새 작업 공간에서는 목록이 비어 있으면 정상입니다. 신뢰하는 에이전트에만 권한을 주고 도구 호출 기록에서 목록 조회를 확인하세요. 화면 제어와 재생은 별도 승인이 필요하도록 운영하세요. [UUID와 토큰을 이용한 격리 설정](openbot-local.ko.md)도 참고하세요.

## Let the user demonstrate

Enable browser recording on the host after installing the launcher. Use a graphical login with a default browser. The following installs only the web viewer dependencies in a dedicated Python environment.

```sh
python3 -m venv "$HOME/.local/share/rpa-sandbox/web-env"
"$HOME/.local/share/rpa-sandbox/web-env/bin/python" -m pip install novnc==1.3.0 websockify==0.13.0
```

Set RPA_VNC_HOST and RPA_VNC_PORT on the MCP server to the intended VNC guest (default 127.0.0.1 port 5900). Reconnect the server. Say “내가 만들게” or “I'll demonstrate.” The agent should call `rpa_record_start` with `open_browser=true`. The recorder opens on the host, which may be a different computer from your chat. If a model only describes the tool, invoke it directly with that argument and check the trace. The recording begins when the tool starts. Keep the session alive until you stop. Only interact inside its VNC view. Never enter secrets as plain text, publish the private session link or share a desktop with an untrusted agent.

웹 레코더는 에이전트가 실행되는 컴퓨터에서 열립니다. 위 명령으로 웹 구성 요소를 설치한 뒤 녹화할 VNC 화면을 연결하세요. 일반 MCP 대화에서는 모델이 `rpa_record_start`를 `open_browser=true`로 호출했는지 도구 기록을 확인하세요. 모델 판단 없이 “내가 만들께”를 처리하려면 [녹화 전용 에이전트](../../../integrations/openbot-recorder/README.md)를 선택하세요. 그 안에서 클릭과 입력을 보여 주고 완료되면 녹화를 중지하세요. 본인 컴퓨터의 다른 창은 녹화되지 않습니다. 비밀번호는 일반 키 입력으로 남기지 마세요.
