# Podman 또는 Docker로 Debian VNC 데스크톱 만들기

[English](container.en.md) · [VM 데스크톱](vm.ko.md) · [레코더 설정](../guide.ko.md)

[Containerfile](container/Containerfile)로 Debian 13에 Firefox ESR, xterm, Openbox, TigerVNC를 설치합니다. [시작 스크립트](container/desktop.sh)는 `sandbox` 사용자로 1920 × 1080 X11 데스크톱을 열고 화면 꺼짐을 비활성화합니다. 그래픽 로그인 창은 없습니다. GNOME Shell에서 앱을 시작하도록 녹화한 워크플로는 Openbox에 맞춰 시작 단계를 바꾸거나 GNOME VM에서 실행하세요.

### 1. Mac에서 엔진 시작

- **Podman** — Podman을 설치하고 `podman machine list`로 상태를 확인합니다. 처음 쓰는 설치라면 `podman machine init`을 한 번 실행한 뒤 `podman machine start`로 시작합니다. 이미 실행 중이면 그대로 사용합니다. 터미널에서 `engine=podman`을 지정합니다. [Podman machine](https://docs.podman.io/en/latest/markdown/podman-machine-init.1.html)
- **Docker** — Docker Desktop을 열고 엔진 시작이 끝날 때까지 기다립니다. 터미널에서 `engine=docker`를 지정합니다. [Mac용 Docker Desktop](https://docs.docker.com/desktop/setup/install/mac-install/)

### 2. 이미지 빌드와 VNC 비밀번호 설정

저장소 루트에서 `engine`을 지정한 같은 터미널로 실행합니다. 이름 있는 볼륨에 VNC 비밀번호 파일을 두면 컨테이너를 다시 만들어도 보존됩니다. 프롬프트에 전용 VNC 비밀번호를 입력합니다. 보기 전용 비밀번호를 별도로 만들지 묻는다면 이 재생 예제에서는 아니요를 선택합니다.

```sh
"$engine" info >/dev/null
"$engine" build -t localhost/rpa-vnc:guide -f docs/sandbox/container/Containerfile docs/sandbox/container
"$engine" volume create rpa-vnc-auth
"$engine" run --rm -it -v rpa-vnc-auth:/home/sandbox/vnc \
  localhost/rpa-vnc:guide tigervncpasswd /home/sandbox/vnc/passwd
```

### 3. 데스크톱 실행과 접속

```sh
"$engine" run -d --name rpa-vnc-desktop --shm-size=512m \
  -p 127.0.0.1:5903:5901 -v rpa-vnc-auth:/home/sandbox/vnc \
  localhost/rpa-vnc:guide
"$engine" port rpa-vnc-desktop
"$engine" logs --tail 15 rpa-vnc-desktop
nc -w 3 127.0.0.1 5903
```

`RFB` 응답을 확인한 뒤 Ctrl+C로 닫습니다. **Mac에서 실행하는 RPA Sandbox**에 호스트 `127.0.0.1`, 포트 **5903**, 2단계에서 정한 비밀번호를 입력합니다. 컨테이너 안의 서버 포트는 **5901**입니다. 기본 VNC 인증은 비밀번호의 앞 8자를 사용하므로 호스트 바인딩을 루프백으로 유지합니다. 5903이 사용 중이면 포트 매핑의 호스트 포트와 레코더 설정만 함께 바꿉니다. [Docker 포트 게시](https://docs.docker.com/engine/network/port-publishing/) · [Podman run](https://docs.podman.io/en/latest/markdown/podman-run.1.html)

![실행 중인 컨테이너의 Openbox 데스크톱에 열린 xterm과 Firefox](../media/sandbox/container-desktop.png)

xterm에서 `whoami`, `xrandr --current`, `xset q`를 실행해 현재 해상도와 화면 보호기 시간 제한 0을 확인합니다. 컨테이너는 자체 루프백 주소를 사용합니다. Mac에서 서비스하는 앱을 열 때는 Firefox에서 도달할 수 있는 호스트 주소를 사용하세요. Docker Desktop은 `host.docker.internal`을 제공하고 Podman에서는 일반적으로 `host.containers.internal`을 쓸 수 있습니다. 컨테이너 안에서 접속을 확인합니다.

![Debian 13 컨테이너에서 확인한 sandbox 사용자, 1920 × 1080 해상도와 화면 시간 제한 0](../media/sandbox/container-check.png)

### 4. 중지와 재시작

```sh
"$engine" stop rpa-vnc-desktop
"$engine" start rpa-vnc-desktop
```

재시작한 뒤 같은 호스트 포트로 다시 연결해 새 데스크톱을 확인합니다. 중지·시작 시 홈 파일은 유지됩니다. 컨테이너를 삭제하면 쓰기 레이어도 사라집니다. 위 볼륨이 보존하는 범위는 비밀번호 디렉터리입니다. 연결이 거부되면 `"$engine" ps -a`, 컨테이너 로그, 게시 포트 순으로 확인합니다. 인증 오류라면 2단계의 비밀번호와 볼륨을 확인합니다.

## 설치부터 첫 Robot 테스트까지 따라 하기

[한국어·영어 자막 영상 · 1분 9초](../media/sandbox/robot-vnc-setup.mp4)

macOS 터미널에서 실제로 설치하고 Podman의 Debian 데스크톱에 접속한 영상입니다. 0:00 Python 환경과 Robot Framework 설치 · 0:16 이미지와 VNC 비밀번호 · 0:29 포트 연결 · 0:42 Robot 실행 · 0:55 게스트 화면 · 1:02 HTML 보고서.

저장소 루트에서 아래 명령을 실행합니다. 영어 Firefox 창에 포커스를 맞추고, Apple Command Line Tools를 사용 가능한 상태로 준비합니다. 위 가이드의 호스트 포트는 5903이며 영상에서는 별도 인스턴스에 5904를 사용합니다. VNC 비밀번호는 화면에 표시되지 않습니다.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export RPA_VNC_HOST=127.0.0.1 RPA_VNC_PORT=5903
printf 'VNC password: '
read -rs VNC_PASSWORD
printf '\n'
export VNC_PASSWORD
robot -d results/vnc docs/sandbox/robot-demo/smoke.robot
unset VNC_PASSWORD
open results/vnc/report.html
```
