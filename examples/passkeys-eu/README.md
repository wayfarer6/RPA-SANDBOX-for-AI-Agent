# KeePassXC 패스키 로그인 시연

Debian의 Firefox와 KeePassXC에서 저장된 **passkeys.eu** 데모 패스키로 로그인합니다. 레코더는 VNC 주소창에 URL을 입력하고 OCR로 찾은 화면 좌표를 클릭합니다. 비밀번호, 이메일, 개인 키를 스크립트에 넣을 필요가 없습니다.

## 시작 화면

1. KeePassXC에서 데모 패스키가 있는 데이터베이스를 직접 엽니다. Firefox의 KeePassXC-Browser 아이콘을 눌러 연결 상태를 확인합니다. KeePassXC를 브라우저보다 늦게 열어 연결 오류가 뜨면 확장 창의 **Reload**를 누릅니다.
2. 영어 UI인 Firefox를 전면에 두고 주소창을 보이게 합니다. 패스키는 사이트에 이미 등록돼 있어야 합니다. 사이트에 로그인된 상태라면 **Log out**을 먼저 누릅니다.
3. RPA Sandbox에서 이 폴더를 녹화 폴더로 선택하고 게스트 VNC에 연결합니다. 웹 툴바에서 **passkeys.eu | Sign in with KeePassXC**를 선택하고 **Replay Selected .py**를 누릅니다.

## 성공 판정

기억된 계정에서는 **Login with Passkey**를 클릭합니다. 이메일 입력 화면에서는 KeePassXC-Browser의 저장된 데모 항목을 선택합니다. KeePassXC의 접근 요청이 뜨면 요청 주소와 데모 항목을 확인합니다. 인증 창에서 **Relying Party: passkeys.eu**를 읽은 뒤 **Authenticate**를 클릭합니다. 사이트의 로그인 완료 문구와 **Log out**을 모두 확인해야 성공입니다. 기한 내 확인할 수 없으면 실패로 종료하고 현재 화면을 남깁니다.

저장소 루트에서 Robot Framework로 같은 시나리오를 실행할 수도 있습니다. 기본 VNC 대상은 `127.0.0.1:5900`입니다.

```sh
.venv/bin/python -m robot -d results/passkey examples/passkeys-eu
```

[패스키 데모 사이트](https://passkeys.eu/) · [레코더 웹 툴바 사용법](../../docs/toolbar.ko.md)
