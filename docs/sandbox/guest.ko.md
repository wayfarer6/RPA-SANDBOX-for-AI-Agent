# Debian·Windows 샌드박스의 자동 로그인, 화면 꺼짐 및 절전 설정

[English](guest.en.md) · [VM 만들기](vm.ko.md)

실습 전용 계정을 사용하세요. 자동 로그인을 켜면 VM 콘솔에 접근할 수 있는 사람이 해당 데스크톱을 사용할 수 있습니다. **재부팅 후 자동 로그인**과 **유휴 시 화면 꺼짐·잠금·절전**을 각각 설정합니다. 아래 작업 위치는 **게스트 OS 안**입니다.

## Debian GNOME과 GDM

1. **설정 → 시스템 → 사용자**를 엽니다. 구버전은 설정에 **사용자**가 바로 있습니다. 잠금을 풀고 샌드박스 계정을 선택한 뒤 **자동 로그인**을 켭니다. [GNOME 자동 로그인](https://help.gnome.org/system-admin-guide/login-automatic.html)
2. **전원**에서 **빈 화면(Screen Blank)**을 **안 함**으로 지정하고 사용 가능한 전원 모드의 **자동 절전**을 끕니다. **개인 정보 및 보안 → 화면 잠금**에서 자동 화면 잠금을 끕니다. 터미널을 쓴다면 샌드박스 계정의 그래픽 세션에서 다음 명령을 실행합니다. sudo로 실행하면 다른 계정에 적용됩니다.

   ```sh
   gsettings set org.gnome.desktop.session idle-delay 0
   gsettings set org.gnome.desktop.screensaver lock-enabled false
   gsettings set org.gnome.settings-daemon.plugins.power sleep-inactive-ac-type 'nothing'
   gsettings set org.gnome.settings-daemon.plugins.power sleep-inactive-battery-type 'nothing'
   ```

3. `gsettings get org.gnome.desktop.session idle-delay`와 `gsettings get org.gnome.desktop.screensaver lock-enabled`의 결과가 각각 0과 false인지 확인합니다. 조직 관리 정책이 설정값을 강제할 수 있습니다. [GNOME 전원 정책](https://help.gnome.org/system-admin-guide/logout-automatic.html)

## Debian Xfce와 LightDM

1. `cat /etc/X11/default-display-manager` 결과가 `lightdm`으로 끝나는지 확인합니다. `/etc/lightdm/lightdm.conf.d/` 디렉터리가 없으면 만들고, 관리자 권한으로 그 안의 `50-rpa-autologin.conf`에 아래 내용을 넣습니다. `rpa`는 실제 로컬 사용자 이름으로 바꿉니다.

   ```ini
   [Seat:*]
   autologin-user=rpa
   autologin-user-timeout=0
   ```

2. **설정 → 전원 관리자**의 **시스템** 탭에서 유휴 시 절전 시간을 **안 함**으로 설정합니다. **디스플레이** 탭에서는 각 전원 모드의 **빈 화면**, **절전**, **디스플레이 끄기** 시간을 모두 **안 함**으로 설정합니다. **화면 보호기**에서는 유휴 시 실행과 화면 잠금을 끕니다. Light Locker를 쓰는 이미지라면 해당 설정에서도 자동 잠금을 끕니다. [Xfce 전원 관리자](https://docs.xfce.org/xfce/xfce4-power-manager/preferences)
3. 재부팅해 Xfce 세션과 VNC 자동 시작 항목이 함께 올라오는지 확인합니다. 원복할 때는 추가한 자동 로그인 두 줄을 제거하고 기존 전원·잠금 설정을 복원합니다.

아래 Xfce 공식 화면에서 시스템 유휴 시간과 디스플레이 타이머의 위치를 볼 수 있습니다. 샌드박스에서는 위 절차대로 각 값을 **안 함**으로 설정합니다. [Xfce Docs](https://docs.xfce.org/xfce/xfce4-power-manager/preferences)

![Xfce 시스템 유휴 절전 설정](https://docs.xfce.org/_media/xfce/xfce4-power-manager/xfce4-power-manager-system-tab.png)

![Xfce 디스플레이의 화면 끄기 타이머](https://docs.xfce.org/_media/xfce/xfce4-power-manager/xfce4-power-manager-display-tab.png)

## Windows 11

1. 게스트에서 Microsoft Sysinternals **Autologon**을 관리자 권한으로 실행합니다. 샌드박스 사용자와 비밀번호를 입력합니다. 로컬 계정의 Domain에는 컴퓨터 이름을 넣고 **Enable**을 누릅니다. GUI를 쓰면 암호가 셸 명령 기록에 남지 않습니다. 로컬 관리자는 저장된 자격 증명을 복구할 수 있습니다. 해제할 때는 같은 도구에서 **Disable**을 누릅니다. [Microsoft Autologon](https://learn.microsoft.com/en-us/sysinternals/downloads/autologon)
2. **설정 → 시스템 → 전원 및 배터리 → 화면, 절전 및 최대 절전 모드 시간 제한**에서 전원 연결 시 화면 끄기와 절전 모드를 **안 함**으로 설정합니다. 메뉴 이름은 버전에 따라 다릅니다. 관리자 터미널에서 현재 전원 관리 옵션에 적용하려면 다음 명령을 사용합니다.

   ```powershell
   powercfg /change monitor-timeout-ac 0
   powercfg /change standby-timeout-ac 0
   powercfg /change hibernate-timeout-ac 0
   powercfg /query
   ```

   VM에 배터리가 표시되면 필요한 명령의 `-ac`를 `-dc`로 바꿔 배터리 모드에도 적용합니다. 0은 시간 제한 없음을 뜻합니다. 원복하려면 변경 전 시간(분)을 기록해 둡니다. [Microsoft powercfg](https://learn.microsoft.com/en-us/windows-hardware/design/device-experiences/powercfg-command-line-options)
3. 설정에서 **화면 보호기 변경**을 검색해 **없음**을 선택하고, 가능하면 **다시 시작할 때 로그온 화면 표시**를 해제합니다. 계속 잠기면 **계정 → 로그인 옵션 → 동적 잠금**과 조직의 유휴 잠금 정책을 확인합니다. 조직 관리 장비에서 예외가 필요하면 정책 관리자에게 요청합니다.

## 재부팅과 유휴 상태 검증

게스트를 재부팅하고 VNC로 접속해 OS 비밀번호 입력 없이 지정한 데스크톱이 뜨는지 확인합니다. 기존 화면 꺼짐·절전 시간보다 오래 입력 없이 둔 다음 VNC를 다시 연결해 같은 화면에서 키보드 입력이 되는지 봅니다. 디스크 암호화 해제는 데스크톱 자동 로그인보다 먼저 진행됩니다. VM 전체가 멈추면 Mac 호스트의 절전과 덮개 상태도 확인하세요. 전원을 연결하고 Mac 터미널에서 `caffeinate -i`를 실행하면 Ctrl+C로 종료할 때까지 테스트 중 호스트 유휴 절전을 막을 수 있습니다.
