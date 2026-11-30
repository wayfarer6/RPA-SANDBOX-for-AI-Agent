#!/usr/bin/env bash
set -euo pipefail
export DISPLAY=:99 LANG=C.UTF-8 LC_ALL=C.UTF-8
export OMP_NUM_THREADS=1 PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK=True
export GTK_IM_MODULE=xim SAL_USE_VCLPLUGIN=gtk3
export XDG_RUNTIME_DIR="$HOME/runtime"
install -d -m 0700 "$XDG_RUNTIME_DIR"
base="$HOME/demo"
ev="$HOME/evidence"
work="$HOME/fixture"
py=/opt/rpa-venv/bin/python
bundle=/opt/rpa-bundle
status=0
Xvfb "$DISPLAY" -screen 0 1920x1080x24 -dpi 96 -nolisten tcp >/tmp/demo-xvfb.log 2>&1 &
xpid=$!
trap 'kill "$xpid" 2>/dev/null || true' EXIT
for i in {1..60}; do xdpyinfo >/dev/null 2>&1 && break; kill -0 "$xpid"; sleep 0.25; done
xdpyinfo >/dev/null
xfwm4 --compositor=off >/tmp/demo-wm.log 2>&1 &
x11vnc -display "$DISPLAY" -localhost -rfbport 5900 -nopw -forever -shared   >/tmp/demo-vnc.log 2>&1 &
for i in {1..60}; do (echo > /dev/tcp/127.0.0.1/5900) 2>/dev/null && break; sleep 0.2; done
(echo > /dev/tcp/127.0.0.1/5900) 2>/dev/null
mkdir -p "$ev"/{verified,diagnostics}
maximize() {
  for i in {1..60}; do
    window="$(xdotool search --onlyvisible --class "$1" 2>/dev/null | tail -1 || true)"
    if [[ -n "$window" ]]; then
      xdotool windowactivate --sync "$window"
      wmctrl -i -r "$(printf '0x%x' "$window")" -b add,maximized_vert,maximized_horz
      sleep 1
      return 0
    fi
    sleep .3
  done
  return 1
}
record() {
  local label="$1" recordings="$2"; shift 2
  local video="$ev/diagnostics/$label.mp4"
  local log="$ev/diagnostics/$label.log"
  local done="$ev/verified/$label" rc=0 recorder output
  local before="$HOME/record-before"
  touch "$before"
  ffmpeg -hide_banner -loglevel error -f x11grab -framerate 12 -video_size 1920x1080     -i "$DISPLAY.0" -an -c:v libx264 -threads 2 -preset ultrafast -crf 26 -pix_fmt yuv420p "$video"     >"$ev/diagnostics/$label.ffmpeg.log" 2>&1 &
  recorder=$!
  sleep .8
  timeout 210 "$@" >"$log" 2>&1 || rc=$?
  sleep 1
  kill -INT "$recorder" 2>/dev/null || true
  wait "$recorder" || true
  tail -25 "$log" || true
  if [[ "$rc" == 0 && -s "$video" ]]; then
    shopt -s nullglob
    local -a results=()
    while IFS= read -r -d '' output; do results+=("$output"); done < <(find "$recordings" -mindepth 1 -maxdepth 1 -type d -newer "$before" -print0)
    if [[ "${#results[@]}" == 1 ]] &&
       [[ -s "${results[0]}/$(basename "${results[0]}").py" &&
          -s "${results[0]}/$(basename "${results[0]}").robot" &&
          -s "${results[0]}/meta.json" ]] &&
       ffprobe -v error "$video" &&
       ffmpeg -nostdin -hide_banner -loglevel error -i "$video" -f null -; then
      mkdir -p "$done"
      mv "$video" "$done/demo.mp4"
      cp -R "${results[0]}" "$done/"
      printf 'PASS %s\n' "$label"
      return 0
    fi
  fi
  # Keep only logs and a final synthetic desktop still for diagnosing a failed step.
  import -display "$DISPLAY" -window root -resize 960x540 "$ev/diagnostics/$label.png" || true
  rm -f "$video"
  printf 'NOT VERIFIED %s (code %s)\n' "$label" "$rc"
  status=1
}
office=("$py" "$base/desktop-office/office_demo.py")
case "$SUITE" in
  browser)
    mkdir -p "$HOME/firefox-demo"
    printf 'user_pref("browser.aboutwelcome.enabled", false);\nuser_pref("browser.startup.homepage", "about:blank");\nuser_pref("browser.shell.checkDefaultBrowser", false);\n' > "$HOME/firefox-demo/user.js"
    firefox --no-remote --profile "$HOME/firefox-demo" about:blank >/tmp/demo-firefox.log 2>&1 &
    maximize 'firefox' || { cat /tmp/demo-firefox.log; exit 1; }
    record duckduckgo "$work/recordings" "$py" "$base/browser-search/duckduckgo_rpa.py" --mcpb-dir "$bundle" --out "$work"
    ;;
  office|evolution)
    profile="$HOME/office-profile"
    "${office[@]}" prepare --work "$work" --profile "$profile"
    args=(--work "$work" --mcpb-dir "$bundle" --guest-path "$work")
    if [[ "$SUITE" == office ]]; then
      mkdir -p "$profile/user"
      cat > "$profile/user/registrymodifications.xcu" <<'XML'
<?xml version="1.0" encoding="UTF-8"?>
<oor:items xmlns:oor="http://openoffice.org/2001/registry">
  <item oor:path="/org.openoffice.Office.Common/Misc"><prop oor:name="ShowTipOfTheDay" oor:op="fuse"><value>false</value></prop></item>
  <item oor:path="/org.openoffice.Office.Common/Misc"><prop oor:name="FirstRun" oor:op="fuse"><value>false</value></prop></item>
</oor:items>
XML
      soffice "-env:UserInstallation=file://$profile" --norestore --nofirststartwizard --writer >/tmp/demo-writer.log 2>&1 &
      maximize 'libreoffice' || { cat /tmp/demo-writer.log; exit 1; }
      record writer-create "$work/recordings" "${office[@]}" writer-create "${args[@]}"
      if [[ -s "$work/writer-created.odt" ]]; then
        record writer-edit "$work/recordings" "${office[@]}" writer-edit "${args[@]}"
      else
        printf 'SKIP writer-edit: requires the Writer create result\n'
        status=1
      fi
      soffice "-env:UserInstallation=file://$profile" --norestore --nofirststartwizard --calc >/tmp/demo-calc.log 2>&1 &
      sleep 2
      maximize 'libreoffice' || { cat /tmp/demo-calc.log; exit 1; }
      record calc-macro "$work/recordings" "${office[@]}" calc-macro "${args[@]}"
    else
      "$py" "$base/recording-check/seed_evolution.py" "$work"
      evolution --offline >/tmp/demo-evolution.log 2>&1 &
      maximize 'evolution' || { cat /tmp/demo-evolution.log; exit 1; }
      record calendar-read "$work/recordings" "${office[@]}" calendar-read "${args[@]}"
      record calendar-add "$work/recordings" "${office[@]}" calendar-add "${args[@]}"         --title 'RPA demo appointment' --start '2026-12-03T14:00:00+09:00' --end '2026-12-03T14:30:00+09:00'
      record mail-draft "$work/recordings" "${office[@]}" mail-draft "${args[@]}"
    fi
    ;;
esac
exit "$status"
