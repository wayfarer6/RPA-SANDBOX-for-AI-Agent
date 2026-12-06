# macOS에서 UTM 또는 VirtualBox로 VNC 샌드박스 만들기

[English](vm.en.md) · [게스트 자동 로그인과 절전 설정](guest.ko.md) · [컨테이너 데스크톱](container.ko.md)

| 예제 | 원격 화면을 제공하는 곳 | Mac에서 연결할 VNC 주소 |
| --- | --- | --- |
| UTM의 QEMU, Debian 또는 Windows | QEMU가 부팅 화면부터 VM 디스플레이를 공유 | `127.0.0.1:5900` |
| VirtualBox, Debian Xfce 또는 Windows | 게스트의 VNC 서버가 NAT를 통해 데스크톱을 공유 | `127.0.0.1:5902` |

### macOS에서 UTM 사용

1. UTM을 설치하고 **새 가상 머신 만들기 → 가상화(Virtualize)**에서 Linux 또는 Windows를 선택합니다. Apple Silicon은 Debian arm64 또는 Windows 11 Arm64 설치 이미지, Intel Mac은 x86-64 이미지를 사용합니다. 이 절차에서는 **QEMU** 백엔드를 선택합니다. VM 편집기에 QEMU 항목이 있는지 확인하고 디스플레이 장치와 공유 네트워크를 사용합니다. [UTM Windows 설치](https://docs.getutm.app/guides/windows/) · [UTM Linux 게스트](https://docs.getutm.app/guest-support/linux/)
2. 설치 ISO를 연결하고 OS에 맞게 디스크와 메모리를 배정한 다음 부팅해 설치합니다. Debian은 그래픽 데스크톱을 선택하고, Windows는 UTM의 설치 마법사를 따라 게스트 도구까지 설치합니다. 설치 ISO를 분리하고 데스크톱이 부팅되는지 확인한 뒤 게스트를 종료합니다.
3. VM 편집기에서 **QEMU → 파라미터 → Custom Arguments**를 엽니다. 아래 화면처럼 `-vnc 127.0.0.1:0`을 추가합니다. 한 줄에 인수 하나를 받는 버전이라면 `-vnc`와 `127.0.0.1:0`을 각각 추가합니다. 생성된 Command Line에 옵션과 값이 들어갔는지 확인하고 저장한 뒤 VM을 시작합니다. [UTM QEMU 설정](https://docs.getutm.app/settings-qemu/qemu/) · [QEMU 디스플레이 옵션](https://www.qemu.org/docs/master/system/invocation.html)
4. 디스플레이 번호 0은 TCP 5900에 대응합니다. 다른 VM이 이미 쓰고 있다면 `127.0.0.1:1`로 지정하고 5901에 연결합니다. 예제 설정에서는 같은 Mac의 로컬 프로세스가 VNC 비밀번호 없이 접속할 수 있으므로 루프백 바인딩을 유지합니다.
5. 게스트에서 [자동 로그인, 화면 꺼짐 및 절전 설정](guest.ko.md)을 적용합니다. 화면은 **1920 × 1080, 배율 100%**, 브라우저 확대율은 100%로 맞춥니다. 실행 중에는 Mac도 깨어 있어야 합니다.

![UTM QEMU 파라미터에 입력한 -vnc 127.0.0.1:0](../media/sandbox/utm-qemu-vnc.png)

### macOS에서 VirtualBox 사용

1. Mac CPU에 맞는 VirtualBox를 설치합니다. VM을 만들고 같은 아키텍처의 지원되는 게스트 설치 이미지를 연결합니다. 어댑터 1은 **NAT**로 두고 그래픽 데스크톱을 설치합니다. 아래 Debian Xfce 예제는 X11 세션을 사용합니다. Windows는 특히 Apple Silicon에서 사용 중인 VirtualBox 버전의 게스트 지원 여부를 먼저 확인합니다. [VirtualBox 사용 설명서](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/)
2. VM을 종료하고 **설정 → 네트워크 → 어댑터 1 → NAT → 포트 포워딩**에서 TCP 규칙을 추가합니다. 호스트 IP는 `127.0.0.1`, 호스트 포트는 `5902`, 게스트 IP는 공란(NAT DHCP), 게스트 포트는 `5900`으로 둡니다. VM을 부팅합니다. VirtualBox 기본 원격 디스플레이는 RDP를 사용하므로 여기서는 게스트에 VNC 서버를 설치합니다. [Oracle NAT 포트 포워딩](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/networkingdetails.html)
3. **Debian Xfce**에서는 그래픽 세션의 터미널을 열어 아래 명령을 실행합니다. 설치만 sudo로 진행하고 비밀번호 생성과 서버 실행은 샌드박스 사용자 계정에서 합니다.

   ```sh
   sudo apt update
   sudo apt install x11vnc
   mkdir -p -m 700 ~/.vnc
   x11vnc -storepasswd ~/.vnc/passwd
   x11vnc -display "$DISPLAY" -rfbport 5900 -rfbauth "$HOME/.vnc/passwd" -forever -shared
   ```

   **설정 → 세션 및 시작 → 프로그램 자동 시작**에 마지막 명령을 추가합니다. 자동 시작 항목에는 실제 디스플레이 번호와 절대 경로를 씁니다. 예를 들어 `echo "$DISPLAY"`가 `:0`이고 계정이 rpa라면 `x11vnc -display :0 -rfbport 5900 -rfbauth /home/rpa/.vnc/passwd -forever -shared`입니다. 터미널의 시험 서버는 Ctrl+C로 닫고 재부팅해 자동 시작을 검증합니다. [Debian x11vnc 설명서](https://manpages.debian.org/trixie/x11vnc/x11vnc.1.en.html)
4. **Windows x64**에서는 게스트에 TightVNC Server를 설치하고 서비스 등록과 자동 시작을 선택합니다. **Primary/control** 비밀번호를 지정하고 게스트 NAT 인터페이스의 TCP 5900 접속을 허용합니다. Windows 방화벽에서 막히면 해당 인터페이스와 프로필에 서버를 허용하고 VM 네트워크는 NAT로 유지합니다. [TightVNC Windows 문서](https://www.tightvnc.com/docs.php)
5. [게스트 설정](guest.ko.md)을 적용하고 재부팅한 뒤 Mac에서 `127.0.0.1:5902`로 연결합니다. 포트가 열려 있어도 화면이 안 나오면 게스트의 VNC 서비스 실행 여부와 Debian 데스크톱의 로그인 여부를 확인합니다.

![VirtualBox에서 실행한 Debian 데모 화면](../media/juice-shop-demo.jpg)

### RPA Sandbox에서 입력까지 확인하기

Mac에서 `nc -w 3 127.0.0.1 5900`을 실행합니다(VirtualBox 예제는 5902). VNC 서버라면 `RFB`로 시작하는 응답이 옵니다. Ctrl+C로 닫습니다. **RPA Sandbox → Setup & Diagnostics → Configure VNC Target**에서 위에서 선택한 호스트, TCP 포트, VNC 비밀번호를 입력합니다. **Check Environment and VNC**를 실행한 뒤 뷰어에서 게스트 텍스트 편집기에 `aA1!`를 입력해 포커스와 자판을 확인합니다. 레코더의 **Display Scale**은 **1.0**으로 둡니다. 자동화할 웹 앱 주소는 게스트 브라우저에서 별도로 엽니다. [레코더 사용 가이드](../guide.ko.md)

![이전 VS Code 확장 화면의 Setup 및 VNC 설정 예시](../media/vscode/vscode-sidebar.png)

![Recorder GUI에서 VNC 대상과 실행 설정 확인](../media/recorder/recorder-gui.png)
