#!/bin/sh
# Offline fixture for the dedicated AltoroJ sandbox. The transfer stages never call this.
set -eu
podman stop altoro-rpa-bank >/dev/null
trap 'podman start altoro-rpa-bank >/dev/null' EXIT
podman run --rm -v altoro-demo-db:/root/altoro localhost/rpa-altoro-demo \
    java -cp '/usr/local/tomcat/webapps/altoromutual/WEB-INF/lib/*' \
    /opt/demo/OpeningDeposit.java "${RPA_VAR_ALTORO_USER:-rpa_demo}"
podman start altoro-rpa-bank >/dev/null
trap - EXIT
for attempt in $(seq 1 30); do
    if podman exec altoro-rpa-bank curl -fsS http://127.0.0.1:8080/altoromutual/login.jsp >/dev/null 2>&1; then
        exit 0
    fi
    sleep 1
done
echo 'The bank was restarted; check its startup log.' >&2
exit 1
