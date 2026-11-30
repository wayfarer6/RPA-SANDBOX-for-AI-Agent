"""Command line for Self-hosted Agent Sandbox on Linux."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.error import HTTPError
from urllib.request import ProxyHandler, build_opener

HELP = """Self-hosted Agent Sandbox · RPA Sandbox for VPS

Usage: rpa-sandbox <command>
  help                      Show CLI commands and installer options
  status                    Show gateway, environment and service status
  start                     Run the gateway in the foreground
  doctor [URL TOKEN_FILE]   Verify MCP initialize and tools/list (no replay)
  service install           Register the current install with systemd --user
  service status            Show the user service status
  manage ...                Manage fixed or isolated environments, tokens and origins

Installer: bash install.sh [--home DIR] [--python PYTHON]
                           [--ocr none|paddle] [--port PORT]
                           [--bundle-tag vX.Y.Z] [--no-start] [--install-deps] [--dry-run]
Defaults: ~/rpa-sandbox, no OCR packages, 127.0.0.1:8787, start systemd user service.
"""


def run(args, timeout=4):
    try:
        return subprocess.run(args, check=False, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return None


def gateway_ok(port, profile):
    try:
        build_opener(ProxyHandler({})).open(f"http://127.0.0.1:{port}/mcp/{profile}", timeout=2).close()
    except HTTPError as error:
        return error.code == 401 and "RPA Sandbox MCP" in error.headers.get("WWW-Authenticate", "")
    except OSError:
        pass
    return False


def show_status(root, doc, unit):
    port=doc["port"]
    print("Self-hosted Agent Sandbox")
    print("  Install:       "+str(root))
    print(f"  Gateway:       {'running' if gateway_ok(port, next(iter(doc['environments']))) else 'not responding'} (127.0.0.1:{port})")
    print("  MCPB:          "+Path(doc["bundle"]).name)
    environments = []
    for name, item in doc["environments"].items():
        mode = "isolated: lifecycle" if "isolated_root" in item else "fixed: discovery"
        if item.get("allow_replay"):
            mode += " + replay"
        environments.append(f"{name} ({mode})")
    print("  Environments:  "+", ".join(environments))
    print(f"  Agent tokens:  {len(doc['tokens'])} configured (values hidden)")
    result=run(["systemctl","--user","show",unit+".service","-p","LoadState","-p","ActiveState","-p","UnitFileState"])
    if result and result.returncode==0:
        print("  systemd:       "+" / ".join(x.partition("=")[2] for x in result.stdout.splitlines() if "=" in x))
    else:
        print("  systemd:       user service manager unavailable or unit absent")
    result=run(["tailscale","serve","status"])
    if result and result.returncode==0:
        print("  Tailscale:     matching Serve route found" if f"127.0.0.1:{port}" in result.stdout else "  Tailscale:     no matching Serve route")
    else:
        print("  Tailscale:     Serve status unavailable")
    return 0


def register_unit(root, unit_name):
    if shutil.which("systemctl") is None:
        raise SystemExit("systemctl is not installed.")
    unit_dir=Path(os.environ.get("XDG_CONFIG_HOME") or Path.home()/".config")/"systemd/user"
    unit_dir.mkdir(parents=True, exist_ok=True)
    unit=unit_dir/(unit_name+".service")

    def quote(value):
        return str(value).replace("\\","\\\\").replace('"','\\"').replace("%","%%")

    exe=quote(root/"bin/start.sh").replace("$","$$")
    content=f"""[Unit]
Description=RPA Sandbox for VPS (Self-hosted Agent Sandbox)
After=network.target

[Service]
Type=simple
ExecStart="{exe}"
UMask=0077
NoNewPrivileges=true
Restart=on-failure
RestartSec=3s

[Install]
WantedBy=default.target
"""
    if unit.is_symlink() or (unit.exists() and unit.read_text()!=content):
        raise SystemExit(f"Refusing to replace a different unit: {unit}")
    if not unit.exists():
        with unit.open("x") as f:
            f.write(content)
        unit.chmod(0o644)
    result=run(["systemctl","--user","daemon-reload"])
    if not result or result.returncode:
        print(f"Unit file installed at {unit}, but the user service manager could not be reloaded.")
        print("Run systemctl --user daemon-reload when the user service manager is available.")
        return 1
    print("User unit registered.")
    return 0


def main():
    os.umask(0o077)
    p=argparse.ArgumentParser(add_help=False)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--unit", default="rpa-sandbox")
    args, cmd=p.parse_known_args()
    if not __import__("re").fullmatch(r"rpa-sandbox(?:-[a-z0-9-]{1,32})?", args.unit):
        p.error("Invalid systemd unit name.")
    if cmd in ([],["help"],["--help"],["-h"]):
        print(HELP,end="")
        return 0
    root=args.root
    if cmd==["start"]:
        os.execv(str(root/"bin/start.sh"), [str(root/"bin/start.sh")])
    if cmd==["service","install"]:
        return register_unit(root,args.unit)
    if cmd==["service","status"]:
        return subprocess.call(["systemctl","--user","status",args.unit,"--no-pager"])
    if cmd[:1]==["manage"]:
        return subprocess.call([str(root/"bin/manage.sh"),*cmd[1:]])
    if cmd==["status"] or cmd==["doctor"] or (cmd[:1]==["doctor"] and len(cmd)==3):
        doc=json.loads((root/"config/gateway.json").read_text())
        if cmd==["status"]:
            return show_status(root,doc,args.unit)
        settings = cmd[1:]
        if not settings:
            # Prefer a configured isolated profile with a usable local gateway credential.
            choices = sorted(doc["environments"], key=lambda name: "isolated_root" not in doc["environments"][name])
            for profile in choices:
                token_file = next((root/"config"/(label+".token") for label, item in doc["tokens"].items()
                                   if profile in item["environments"] and (root/"config"/(label+".token")).is_file()), None)
                if token_file is not None:
                    settings = [f"http://127.0.0.1:{doc['port']}/mcp/{profile}", str(token_file)]
                    if "isolated_root" in doc["environments"][profile]:
                        settings.append("--isolated")
                    break
            if not settings:
                p.error("No local gateway bearer was found. Supply doctor URL TOKEN_FILE explicitly.")
        return subprocess.call([sys.executable,str(root/"bin/smoke.py"),*settings])
    print(HELP,file=sys.stderr)
    return 2


if __name__=="__main__":
    raise SystemExit(main())
