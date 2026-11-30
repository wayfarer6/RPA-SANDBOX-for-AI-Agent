# Rakazo에서 RPA Sandbox MCP 연결하기

[English](rakazo-integration.en.md) · [Google 홈 예제](../examples/rakazo-google/README.ko.md)

## RPA Sandbox로 CUA 호출을 줄이면서 에이전트 활용하기

에이전트가 GUI를 직접 조작하면 진행 중 화면을 다시 읽고 다음 입력을 여러 번 판단할 수 있습니다. 이 예제에서는 에이전트가 저장된 워크플로를 고르고 결과를 확인하며, 개별 입력과 화면 확인은 RPA Sandbox가 처리합니다. 모델이 개입하는 단계는 줄일 수 있지만, 실제 호출 횟수를 측정한 결과는 아닙니다.

자체 호스팅한 Rakazo 봇으로 RPA Sandbox의 저장된 워크플로를 찾고, 검사하고, 실행할 수 있습니다. Rakazo는 워크플로를 고르고 결과를 읽습니다. RPA Sandbox는 승인된 VNC 데스크톱에 기록된 입력을 보내고 OCR로 화면을 확인합니다.

```text
Rakazo 봇 → 로컬 stdio MCP 연결 → 호스트의 RPA Sandbox → 전용 VNC 게스트
```

Rakazo의 `/api/mcp`는 외부 클라이언트가 Rakazo를 호출하는 주소입니다. Rakazo 봇에서 RPA Sandbox 도구를 쓰려면 Rakazo에서 별도의 MCP 연동을 추가합니다.

## 1. Linux Docker 호스트에 설치

Docker Engine 및 Compose v2, Bash, curl, Python 3, OCR 런타임을 저장할 디스크 여유가 필요합니다. 설치 스크립트는 `~/Containers/RPA-Sandbox`에 파일을 두고 GitHub 릴리스의 SHA-256을 확인한 뒤, Python 3.11 CPU OCR 이미지를 빌드해 MCP 서비스를 시작합니다. 외부 포트는 열지 않습니다. 첫 빌드와 OCR 모델 다운로드는 몇 분 걸릴 수 있습니다.

[Linux 설치 스크립트](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/tree/linux/sandbox-mcp/examples/rakazo-google/self-host)는 별도 브랜치에서 관리합니다. `main`을 내려받은 저장소 루트에서 실행하세요.

```sh
git clone --branch linux/sandbox-mcp --single-branch \
  https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent.git ../rpa-sandbox-linux
bash ../rpa-sandbox-linux/examples/rakazo-google/self-host/install-host.sh
root="$HOME/Containers/RPA-Sandbox"
cp -a examples/rakazo-google/2026-11-30-16-30-00 "$root/recordings/"
# v0.5.34+ only: cp -a examples/rakazo-google/2026-11-30-16-30-01 "$root/recordings/"
```

MCP 네트워크에는 **전용 VNC 테스트 데스크톱**만 연결하세요. 임시 프로필에서 Firefox나 Chromium을 열고 브라우저에 초점을 둡니다. 개인 계정에는 로그인하지 않습니다. 기본 VNC 대상은 Compose 네트워크의 `rpa-google-browser:5900`입니다. 다른 대상을 쓰면 비공개 `$root/local.env`에 `RPA_VNC_HOST`와 `RPA_VNC_PORT`를 지정하세요. VNC 비밀번호가 필요한 경우에만 권한이 `0600`인 그 파일에 `VNC_PASSWORD`를 저장하고, Git이나 프롬프트에는 넣지 않습니다. 설정을 변경한 후 설치 스크립트를 다시 실행하세요. 호스트 방화벽이나 격리된 VM으로 관계없는 사설 서비스에 대한 접근을 막고, 인증 없는 VNC 포트를 외부에 열지 마세요.

```sh
python3 "$root/setup/verify-host.py" "$root"
```

호스트 검사에서 MCP 초기화와 `rpa_list_workflows`를 확인합니다. 작업 파일은 `workspaces/`, 실행을 승인한 녹화는 `recordings/`에 둡니다. 두 폴더는 RPA 서비스만 사용합니다. 가져온 워크플로에는 코드가 들어 있을 수 있으니 봇에게 제공하기 전에 검토하세요.

## 2. Rakazo에 MCP 서버 등록

자체 호스팅 Rakazo는 로컬 stdio MCP를 지원합니다. Rakazo를 Docker로 띄운 경우, MCP 본체가 Linux 호스트에 있더라도 stdio로 실행할 명령은 Rakazo API와 워커 컨테이너 양쪽에서 실행할 수 있어야 합니다.


[Compose 변경 예제](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/blob/linux/sandbox-mcp/examples/rakazo-google/self-host/rakazo-mcp.override.example.yml)를 기존 마운트에 합치세요. Rakazo의 Compose 환경에는 아래 값을 지정합니다.

```dotenv
RPA_HOME=/absolute/path/to/Containers/RPA-Sandbox
MCP_STDIO_ENABLED=true
MCP_STDIO_ALLOWED_COMMANDS=/rpa-bridge/rpa-mcp-relay
RAKAZO_ADMIN_EMAILS=your-verified-rakazo-account@example.org
```

이미 지정된 관리자는 유지하세요. 기본 Rakazo Docker 이미지의 API와 워커는 UID 1000으로 실행됩니다. 이 예제도 UID 1000인 사용자가 설치합니다. 다를 경우 파일 권한을 공개하지 말고 소켓 접근 권한을 맞추세요. 기존 Compose 명령에 변경을 포함해 API와 워커만 다시 생성합니다.

1. 운영자가 RPA 전용 실행기만 두 컨테이너에 제공하도록 설정합니다. 실행기는 지정된 서비스 하나에만 연결하고, 임의 명령이나 호출자가 넘긴 환경 변수를 서비스에 전달하지 않아야 합니다. 이 연동 때문에 Docker 소켓이나 호스트 홈 폴더를 연결하거나, 셸·Python 인터프리터·SSH를 MCP 허용 목록에 추가하지 않습니다.
2. Rakazo API와 워커 모두에 `MCP_STDIO_ENABLED=true`를 지정하고, `MCP_STDIO_ALLOWED_COMMANDS`에 전용 실행기 명령을 넣습니다. 인증된 Rakazo 관리자가 등록해야 합니다. [Rakazo 자체 호스팅 MCP 설정](https://rakazo.com/docs/self-host-integrations/#mcp-servers)을 참고하세요.
3. Rakazo 사이드바에서 **Connect apps → Integrations → + → Manage MCP servers → Add server**를 열고 **STDIO**를 선택합니다. 이름은 **RPA Sandbox**, 명령은 `/rpa-bridge/rpa-mcp-relay`로 지정하고 인수와 환경 변수는 비워 둡니다.
4. **Verify and add** 또는 **Test connection**을 선택합니다. `rpa_list_workflows`, `rpa_inspect_workflow`, `rpa_replay_workflow`가 목록에 보이는지 확인합니다. 대상 Space를 선택한 뒤 데모 봇에서 **Use in this bot**을 누릅니다. 첫 사용 승인이 뜨면 확인합니다.

stdio 연결에 공개 MCP 포트나 Rakazo 전체의 사설 URL 허용은 필요하지 않습니다. RPA Sandbox에 필요한 접근은 자체 파일과 승인된 VNC 대상뿐입니다.

## 3. 봇 채팅에서 테스트

먼저 웹사이트를 열지 않고 워크플로를 조회합니다.

> RPA Sandbox MCP를 사용해 워크플로 목록을 조회하고 “Google | Open the public homepage”를 검사해 줘. 아직 실행하지 말고, 워크플로 ID와 시작 조건을 알려줘.

VNC 게스트에서 Firefox 또는 Chromium을 활성화한 뒤 아래처럼 요청합니다.

> RPA Sandbox MCP로 방금 검사한 “Google | Open the public homepage” 워크플로만 실행해 줘. 도구 응답을 확인해서 홈 화면이 확인됐는지 알려줘. 검색이나 로그인은 하지 말고, 동의 창이나 CAPTCHA가 나타나면 통과하지 말고 멈춰 줘. 검증이 실패하면 이유를 알려줘.

`rpa_replay_workflow` 결과에 `exit_code: 0`과 Google 주소 및 검색 버튼을 확인했다는 메시지가 함께 나오면 성공입니다. 화면을 직접 확인하려면 게스트의 VNC 뷰어를 여세요. MCP 연결 테스트 성공만으로 워크플로 실행이나 페이지 표시가 확인된 것은 아닙니다.

## RPA Sandbox가 더하는 기능

처음 보는 화면을 탐색하거나 한 번만 할 작업에는 Rakazo의 내장 컴퓨터를 그대로 쓰면 됩니다. 사람이 이미 알고 있는 절차를 반복해야 할 때 RPA Sandbox를 함께 씁니다. 사람이 [noVNC 녹화 툴바](toolbar.ko.md)에서 마우스와 키보드 입력을 기록하고, OCR 확인 지점을 추가한 뒤 컬렉션으로 내보내 공유할 수 있습니다. 봇은 승인된 워크플로를 골라 실행하고, 매 단계의 클릭과 입력을 새로 판단하지 않아도 됩니다. 화면 확인에 실패하면 게스트를 보고 녹화를 수정한 뒤 다시 실행합니다. 이 예제는 토큰, 실행 시간, 비용 절감량을 측정하지 않았습니다.

## 4. 기존 데스크톱 재사용과 OCR 없는 실행

환경마다 MCP 연결 하나를 두고 VNC 대상·워크스페이스·녹화 폴더를 고정합니다. 이미 준비된 전용 VNC 데스크톱은 재사용하세요. GUI가 필요 없는 스크립트는 기존 Rakazo 샌드박스에서 바로 실행하고, 처음 보는 화면은 Rakazo가 탐색하며, 반복 작업은 RPA Sandbox로 녹화하고 재생합니다. 한 화면에 두 조작 세션을 동시에 붙이지 마세요. Rakazo의 내장 화면이 자동으로 RPA용 VNC 대상이 되지는 않습니다.

OCR을 쓸 수 없다면 [v0.5.34 이상](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/releases/tag/v0.5.34)에서 검토를 거친 [입력 전용 예제](../examples/rakazo-google/2026-11-30-16-30-01)를 사용합니다.

> RPA Sandbox MCP로 “Google | Send navigation keys (unverified)”만 allow_unverified=true로 실행해 줘. 내가 화면 공유를 승인한 경우에만 마지막 화면을 돌려줘. 종료 코드가 0이어도 페이지가 검증됐다고 말하지 마.

캡처가 승인된 경우에만 `include_image: true`를 추가하세요. 모델이 이미지를 읽지 못하면 사람이 VNC 화면을 확인합니다. 기존 OCR 체크포인트는 건너뛰지 않습니다. 구형 x86에서 PaddlePaddle이 CPU 명령어 오류로 실행되지 않는 경우, 이 글의 v0.5.33 검증 환경에서는 선택형 한·영 Tesseract 어댑터를 썼습니다. `RPA_OCR_BACKEND=tesseract bash ../rpa-sandbox-linux/examples/rakazo-google/self-host/install-host.sh`로 적용합니다. OCR 없는 입력 전용 재생은 Tesseract 플래그 없이 `RPA_RELEASE_VERSION=v0.5.34`로 설치하세요. 두 기능은 서로 다른 경로입니다.

[재생 전후 화면과 실제 검증 범위를 확인하세요.](../examples/rakazo-google/README.ko.md#실제-검증-범위)

## 문제 해결

- **HTTP와 SSE만 보임:** 로그인한 계정이 이메일을 인증했고 `RAKAZO_ADMIN_EMAILS`에 포함되어 있는지 확인하세요. stdio를 켠 뒤 API와 워커를 다시 생성했는지도 확인합니다. 메일 발송 수단이 없는 자체 호스트라면 사용자가 이메일을 인증할 수 있도록 [Rakazo 메일 발송 설정](https://rakazo.com/docs/self-host-integrations/)을 먼저 구성하세요. DB를 편집해 인증을 건너뛰지 않습니다.
- **실행기가 RPA Sandbox에 연결하지 못함:** 호스트에서 `verify-host.py`를 실행하세요. 소켓이 있는지, 마운트 두 개가 모두 읽기 전용인지, 실행할 UID에 소켓 접근 권한이 있는지 확인합니다. 네트워크 포트를 열 필요는 없습니다.
- **Google OCR 확인 실패:** 전용 VNC 게스트 화면을 보세요. 동의 창, CAPTCHA, 로그인 화면 또는 주소 표시줄을 숨기는 전체 화면 모드에서는 확인이 실패할 수 있습니다. 성공으로 보고하지 말고 화면을 직접 확인하세요.
