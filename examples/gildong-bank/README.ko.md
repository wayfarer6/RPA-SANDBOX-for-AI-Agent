# RPA Bank · Gildong 은행 한영 예제

[English](README.md) · [에이전트 데모 안내](../../docs/examples/banking-agents.ko.md) · [Windows·VirtualBox·VNC 설정](../../docs/sandbox/windows-virtualbox-vnc.ko.md)

[한국어 상황극 영상 (1분 19초)](../../docs/media/gildong-bank/roleplay.ko.mp4): 사용자 요청에 따라 RPA Sandbox MCP가 두 가상 은행 화면을 조작하고, 모의 이체를 양쪽에서 확인합니다. 실제 VNC 녹화에 한국어 합성 내레이션을 더했습니다.

한국어/영어 전환을 지원하는 가상 은행 두 곳과 금융상품 금리 비교 페이지입니다. 두 은행은 잔액, 거래 내역, 자동이체 등을 하나의 SQLite DB로 공유합니다. Python 3 표준 라이브러리만 사용하므로 추가 패키지 설치가 필요 없습니다.

저장소 루트에서 실행합니다.

```sh
python3 examples/gildong-bank/start_banks.py
```

| 화면 | 로컬 접속 주소 |
| --- | --- |
| RPA Bank | http://localhost:8765/ |
| Gildong 은행 | http://localhost:8766/ |
| 금리 비교 | http://localhost:8765/financial_rates.html |

금리 비교 페이지는 8766 포트에서도 열립니다. 각 주소에 `?lang=en`을 붙이면 영어로 열리며, 화면의 언어 전환 버튼도 사용할 수 있습니다.

두 서버 모두 `0.0.0.0`(모든 IPv4 인터페이스)에서 수신합니다. 다른 PC나 VNC 데스크톱에서는 `localhost` 대신 서버의 접속 가능한 IP 또는 호스트 이름을 사용하세요. 서버 IP가 바뀌어도 코드 수정은 필요 없습니다. 네트워크 경로와 방화벽에서 TCP 8765·8766 포트에 접근할 수 있어야 합니다. `0.0.0.0`은 서버 바인딩 주소이며 원격 브라우저에 입력하는 목적지 주소가 아닙니다.

한 은행만 실행하려면 `python3 examples/gildong-bank/rpa_server.py`(8765) 또는 `python3 examples/gildong-bank/gildong_server.py`(8766)를 사용하세요. 파일 경로는 스크립트 위치 기준이므로 다른 작업 디렉터리에서도 실행할 수 있습니다. 종료는 Ctrl+C입니다.

최초 실행 시 예제 폴더에 `rpa_bank.sqlite`가 생성되며 Git에서는 제외됩니다. 초기화하려면 두 서버를 종료한 뒤 이 파일을 삭제하세요. 인증 없이 상태를 공유하는 실습용 앱이므로 신뢰할 수 있는 실습 네트워크에서 가상 데이터로 사용하세요.

이 예제는 녹화 대상 웹 앱을 제공합니다. RPA Sandbox에서 해당 주소의 작업을 녹화해 재사용 가능한 리플레이 스크립트를 만들 수 있습니다.

## 스마트 예금 이동

[한국어 시나리오와 영상](../../docs/examples/deposit-strategy.ko.md) · [English scenario and video](../../docs/examples/deposit-strategy.en.md)

추가된 `/deposit_strategy.html` 페이지는 중도해지 손실과 자금 필요일을 반영하여 이동·유지 판단을 설명합니다. 계산기와 실제 VNC 녹화 단계는 `strategy/`에 있습니다.
