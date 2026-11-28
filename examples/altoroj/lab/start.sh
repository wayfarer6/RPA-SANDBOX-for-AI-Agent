#!/bin/sh
# Run against a local Podman engine. Browser and bank share a private network namespace.
set -eu
cd "$(dirname "$0")"
if podman pod exists altoro-rpa-demo; then
    echo 'The demo pod already exists. Use podman pod start altoro-rpa-demo to resume.' >&2
    exit 1
fi
if [ ! -f altoromutual.war ]; then
    curl --fail --location --output altoromutual.war.tmp \
        https://github.com/HCL-TECH-SOFTWARE/AltoroJ/releases/download/v3.4/altoromutual.war
    mv altoromutual.war.tmp altoromutual.war
fi
# The Containerfile verifies the release checksum before installing it.
podman build -t localhost/rpa-altoro-demo .
browser=docker.io/selenium/standalone-chromium@sha256:63b48b7cfab51ae3604bd11f83d62146961f707bebbce4f98ac542e0be29b645
podman pull "$browser"
podman volume create --ignore altoro-demo-db
podman pod create --name altoro-rpa-demo -p 127.0.0.1:4447:4444 -p 127.0.0.1:5905:5900
podman run -d --name altoro-rpa-bank --pod altoro-rpa-demo -v altoro-demo-db:/root/altoro localhost/rpa-altoro-demo
podman run -d --name altoro-rpa-browser --pod altoro-rpa-demo --shm-size=1g \
    -e SE_NODE_SESSION_TIMEOUT=1800 "$browser"
for attempt in $(seq 1 60); do
    if curl -fsS http://127.0.0.1:4447/status 2>/dev/null | grep -Eq '"ready"[[:space:]]*:[[:space:]]*true' &&
        podman exec altoro-rpa-bank curl -fsS http://127.0.0.1:8080/altoromutual/login.jsp >/dev/null 2>&1; then
        echo 'Ready: WebDriver 127.0.0.1:4447, VNC 127.0.0.1:5905'
        exit 0
    fi
    sleep 1
done
echo 'Check the altoro-rpa-bank and altoro-rpa-browser container logs.' >&2
exit 1
