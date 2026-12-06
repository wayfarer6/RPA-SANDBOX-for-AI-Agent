# Windows 호스트에서 VirtualBox와 VNC로 데스크톱 두 개 구성하기

[English](windows-virtualbox-vnc.en.md) · [은행 에이전트 데모](../examples/banking-agents.ko.md)

두 에이전트가 독립적인 브라우저 세션을 사용할 수 있도록 Windows 게스트를 두 개 구성합니다. 호스트의 `127.0.0.1:5901`은 RPA Bank, `127.0.0.1:5900`은 Gildong 은행 데스크톱으로 연결합니다. 은행 데모의 잔액과 거래는 모두 가상입니다.

## Windows VM 라이선스

**Windows VM에는 해당 가상 인스턴스를 사용할 수 있는 별도의 유효한 Windows 라이선스 또는 가상화 사용 권한이 필요합니다.** 무료 VirtualBox나 VNC를 설치해도 Windows 게스트 라이선스가 제공되지는 않습니다. 물리 호스트에서 사용하는 Windows 라이선스가 추가 게스트까지 자동으로 허용하는 것은 아닙니다. Windows 게스트가 두 개라면 두 인스턴스 모두 사용 권한이 있어야 합니다. 일부 기업용 구독에는 가상화 권한이 포함되므로, 무조건 새 소매 라이선스를 구매한다고 가정하지 말고 실제 보유 라이선스 조건을 확인하세요. [Microsoft Windows 가상화 라이선스 안내](https://www.microsoft.com/licensing/guidance/Windows-11-Licensing-for-Virtual-Desktops)

## 게스트 준비

1. Windows 호스트에 VirtualBox를 설치하고 `RPA-Bank`, `Gildong-Bank` 등의 이름으로 VM 두 개를 만듭니다. 각각 적절한 라이선스가 있는 Windows를 설치합니다.
2. Guest Additions를 설치합니다. 두 게스트의 해상도를 **1920 × 1080**, Windows 디스플레이 배율을 **100%**, 브라우저 확대/축소를 **100%**로 맞춥니다. 제공된 녹화는 영어 은행 UI를 사용합니다.
3. 두 게스트의 네트워크를 NAT로 설정하고, 호스트의 저장소 루트에서 은행을 실행합니다.

   ```powershell
   py -3 examples/gildong-bank/start_banks.py
   ```

4. 게스트 브라우저에서 각각 `http://10.0.2.2:8765/?lang=en`, `http://10.0.2.2:8766/?lang=en`으로 접속합니다. 금리 비교는 두 포트의 `/financial_rates.html?lang=en`입니다. `10.0.2.2`는 VirtualBox 기본 NAT에서 호스트에 접근하는 주소이며, 별도 네트워크 구성에서는 달라질 수 있습니다. [VirtualBox 네트워크 설명서](https://download.virtualbox.org/virtualbox/7.2.10/UserManual.pdf)

레코더는 **호스트의 VNC 포트**에 연결하고, 게스트 브라우저는 **호스트의 HTTP 포트**에 접속합니다. 게스트의 `localhost`는 게스트 자신입니다. 은행의 `0.0.0.0`은 수신용 바인딩 주소이며 브라우저에 입력할 목적지가 아닙니다.

## 방법 A: 오픈소스 VirtualBox VNC 확장

Oracle은 별도의 오픈소스 **VNC** 확장을 문서화하고 있습니다. 실험적·비지원 코드이며 초기에는 소스 배포본으로만 제공된다고 안내하므로, 현재 VirtualBox 버전에 맞는 공식 Windows 설치 파일이 항상 있다고 가정하면 안 됩니다. Oracle VirtualBox Extension Pack의 RDP 기능과는 다릅니다. 한 번에 하나의 VRDE 백엔드만 활성화할 수 있고, VNC 확장은 미국식 키보드 배열을 지원합니다. [Oracle: Other Extension Packs](https://docs.oracle.com/en/virtualization/virtualbox/7.0/user/AdvancedTopics.html#other-extension-packs)

호스트 아키텍처와 VirtualBox 버전에 맞는 신뢰할 수 있는 VNC 확장 빌드가 있다면, 게스트를 종료한 상태에서 PowerShell로 설치합니다.

```powershell
$VBox = "$env:ProgramFiles\Oracle\VirtualBox\VBoxManage.exe"
& $VBox extpack install 'C:\path\to\matching-vnc-build.vbox-extpack'
& $VBox list extpacks
# 이름이 VNC이고 Usable: true인 경우에만 계속합니다.
& $VBox setproperty vrdeextpack VNC
& $VBox modifyvm 'RPA-Bank' --vrde on --vrde-address 127.0.0.1 --vrde-port 5901
& $VBox modifyvm 'Gildong-Bank' --vrde on --vrde-address 127.0.0.1 --vrde-port 5900
```

`VBoxManage modifyvm <VM> --vrde-property VNCPassword=<값>`으로 VM마다 VNC 비밀번호를 설정합니다. 이 값은 VM 설정에 저장되므로 해당 설정 파일을 커밋하거나 실제 계정 비밀번호를 재사용하지 마세요. RPA Sandbox의 VNC 대상 설정에는 각각의 비밀번호를 별도로 입력합니다. 위 명령은 최신 하이픈 형식 옵션을 사용합니다. 구버전이라면 `VBoxManage modifyvm --help`에서 옵션 이름을 확인하세요. [VBoxManage 명령 설명서](https://docs.oracle.com/en/virtualization/virtualbox/7.1/user/vboxmanage.html)

호환되는 VNC 확장을 구할 수 없다면 방법 B를 사용하세요. Oracle의 RDP 확장만 설치한 엔드포인트에는 VNC 레코더가 연결되지 않습니다.

## 방법 B: Windows 게스트 안에 무료 VNC 서버 설치

각 게스트에 Windows용 VNC 서버를 설치합니다. GPL 라이선스의 TightVNC 2가 한 가지 선택지입니다. TightVNC는 주요 버전에 따라 라이선스가 다르므로 필요한 버전과 조건을 확인하세요. [공식 다운로드](https://www.tightvnc.com/download.php) · [라이선스 안내](https://www.tightvnc.com/licensing.php)

각 게스트의 VNC 서버가 TCP 5900에서 수신하도록 설정하고, VNC 비밀번호와 동시 공유 연결을 설정합니다. 게스트 방화벽에서 실습 네트워크의 서버 연결을 허용합니다. VM을 종료한 뒤 호스트에 NAT 포트 포워딩을 추가합니다.

```powershell
$VBox = "$env:ProgramFiles\Oracle\VirtualBox\VBoxManage.exe"
& $VBox modifyvm 'RPA-Bank' --natpf1 'rpa-vnc,tcp,127.0.0.1,5901,,5900'
& $VBox modifyvm 'Gildong-Bank' --natpf1 'gildong-vnc,tcp,127.0.0.1,5900,,5900'
```

네트워크 어댑터 1이 NAT인 구성입니다. 방법 A와 같은 호스트 포트를 동시에 사용하지 마세요. 게스트를 시작하고 Windows 바탕화면에 로그인한 뒤 VNC 서비스가 실행 중인지 확인합니다. 호스트 포워딩은 루프백에 바인딩되어 같은 호스트의 레코더만 접속할 수 있습니다. 다른 PC에서 녹화하려면 보안 터널 등 별도의 연결 구성을 사용하세요.

## RPA Sandbox와 멀티뷰 연결

1. VS Code 창에 작업 폴더 두 개를 추가합니다. **RPA Sandbox → Setup & Diagnostics → Configure VNC Target**에서 각각 `127.0.0.1:5901`, `127.0.0.1:5900`과 해당 비밀번호를 설정합니다.
2. 두 작업 폴더에서 **Check Environment and VNC**를 실행합니다. 선택한 Python 환경에 레코더의 OCR 의존성을 설치하고 Display Scale을 **1.0**으로 맞춥니다.
3. **Open 2x2 Multi-View**를 열어 두 데스크톱이 **Connected**인지 확인합니다. 격자 미리보기는 보기 전용이며, 타일에 포커스를 주면 해당 데스크톱에 입력할 수 있습니다.
4. 각 게스트에 맞는 은행을 엽니다. 녹화와 재생의 브라우저 창 상태를 동일하게 유지하고 은행별 녹화 폴더를 분리합니다.
5. 공유 MCP 워커의 호출은 직렬화합니다. 녹화 중에도 별도 뷰어로 관찰할 수 있지만, 워커가 활성 녹화를 알리면 해당 녹화를 마친 뒤 화면 읽기나 재생을 다시 요청합니다.

연결 상태만으로 거래 성공을 판단하지 마세요. 제출 후 영수증, 잔액, 거래 내역을 확인합니다. 배열이 바뀌는 보안 키패드는 현재 화면을 다시 읽거나 입력 대기로 처리해야 하며, 이전 숫자 좌표를 재사용하면 안 됩니다.

인증 직후 VNC 연결이 끊기면 다른 뷰어가 독점 연결을 사용 중인지 확인하세요. 멀티뷰와 레코더는 공유 연결을 사용해야 합니다. 은행 영상은 실제로 제공된 KVM/QEMU의 Windows 게스트에서 촬영했으며, 이 문서는 별도의 VirtualBox 설정 방법을 설명합니다.
