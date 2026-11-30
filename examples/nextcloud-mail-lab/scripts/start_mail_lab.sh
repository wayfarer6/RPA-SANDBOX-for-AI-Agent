#!/usr/bin/env bash
# Run on a lab host only. Publishes only to the local loopback, never a public interface.
set -euo pipefail
engine="${MAIL_LAB_ENGINE:-podman}"
case "$engine" in podman|docker) ;; *) echo "Use podman or docker" >&2; exit 2;; esac
secret_dir="${1:?Give a new private directory for generated lab credentials}"
test ! -e "$secret_dir" || { echo "Choose a new credential directory" >&2; exit 2; }
umask 077
mkdir "$secret_dir"
python3 -c 'import secrets; print(secrets.token_hex(20))' > "$secret_dir/password"
GREENMAIL_OPTS="-Dgreenmail.hostname=0.0.0.0 -Dgreenmail.smtp.port=3025 -Dgreenmail.imap.port=3143 -Dgreenmail.users=rpa-test:$(cat "$secret_dir/password")@example.invalid"
export GREENMAIL_OPTS
"$engine" run -d --name demo-mailserver --restart=no --cap-drop=all --security-opt=no-new-privileges -e GREENMAIL_OPTS \
    -p 127.0.0.1:23025:3025 -p 127.0.0.1:23143:3143 docker.io/greenmail/standalone:2.1.15 >/dev/null
"$engine" port demo-mailserver
