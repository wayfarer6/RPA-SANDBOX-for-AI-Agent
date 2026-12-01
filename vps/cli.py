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

from gateway import SANDBOX_ID, SANDBOX_TOKEN, load_config

HELP = """Self-hosted Agent Sandbox · RPA Sandbox for VPS

Usage: rpa-sandbox <command>
  help                      Show CLI commands and installer options
  status                    Show gateway, environment and service status
  start                     Run the gateway in the foreground
  doctor [URL TOKEN_FILE]   Verify MCP initialize and tools/list (no replay)
  service install           Register the current install with systemd --user
  service status            Show the user service status
  manage ...                Manage fixed or isolated environments, tokens and origins
  sandbox [--profile NAME] list
                            List sandbox IDs and names without revealing tokens
  sandbox [--profile NAME] create NAME [--sandbox-name LABEL]
                            Allocate a sandbox without starting a desktop
  sandbox [--profile NAME] show UUID [--include-token]
                            Show details; opt in explicitly to reveal the token
  sandbox [--profile NAME] dispose UUID --confirm
                            Permanently delete a sandbox and invalidate its token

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


def manage_sandbox(config_path, arguments):
    parser = argparse.ArgumentParser(prog="rpa-sandbox sandbox",
                                     description="Manage sandboxes owned by this server account.")
    parser.add_argument("--profile", help="Name of an isolated MCP profile from the private gateway config.")
    subcommands = parser.add_subparsers(dest="operation", required=True)
    subcommands.add_parser("list", help="List sandbox IDs and display names.")
    create = subcommands.add_parser("create", help="Allocate a sandbox without starting its desktop.")
    create.add_argument("name", help="The agent's display name.")
    create.add_argument("--sandbox-name", help="Optional sandbox display name.")
    show = subcommands.add_parser("show", help="Show the sandbox metadata.")
    show.add_argument("uuid", help="The sandbox UUID.")
    show.add_argument("--include-token", action="store_true",
                      help="Explicitly print the secret. Do not use in shared terminals or logs.")
    dispose = subcommands.add_parser("dispose", help="Permanently delete a sandbox and invalidate its token.")
    dispose.add_argument("uuid", help="The sandbox UUID.")
    dispose.add_argument("--confirm", action="store_true", required=True,
                         help="Confirm permanent deletion of the sandbox and its data.")
    for verb, help_text in (("takeover", "Block agent control of a sandbox."),
                            ("release-control", "Return control without restarting workflows.")):
        subcommands.add_parser(verb, help=help_text).add_argument("uuid")
    selected = parser.parse_args(arguments)
    try:
        profiles = load_config(config_path)[2]
    except (OSError, ValueError) as error:
        parser.error(f"Unable to load the private gateway configuration: {error}")
    choices = {name: profile for name, profile in profiles.items() if profile.isolated_root}
    if selected.profile:
        if selected.profile not in choices:
            parser.error("The selected name does not identify an isolated MCP profile.")
        profile = choices[selected.profile]
    elif len(choices) != 1:
        parser.error("Select an existing isolated MCP profile with --profile NAME.")
    else:
        profile = next(iter(choices.values()))
    implementation = Path(profile.server).with_name("isolated.py")
    if not implementation.is_file():
        parser.error("The selected MCPB does not support sandbox administration.")
    command = [profile.python, str(implementation), "--root", profile.isolated_root,
               "--engine", profile.env["RPA_ISOLATED_ENGINE"], "--limit", profile.env["RPA_ISOLATED_LIMIT"],
               selected.operation]
    if selected.operation == "create":
        if selected.sandbox_name is not None:
            command += ["--sandbox-name=" + selected.sandbox_name]
        command += ["--", selected.name]
    elif selected.operation in {"show", "dispose", "takeover", "release-control"}:
        if not SANDBOX_ID.fullmatch(selected.uuid):
            parser.error("Use the sandbox UUID returned by sandbox list or create.")
        command.append(selected.uuid)
        if selected.operation == "dispose":
            command.append("--confirm")
        elif selected.operation == "show" and selected.include_token:
            command.append("--include-token")
    try:
        deadline = 90 if selected.operation == "dispose" else 15
        result = subprocess.run(command, capture_output=True, text=True, timeout=deadline, check=True)
        document = json.loads(result.stdout)
        rows = document["sandboxes"] if selected.operation == "list" else [document]
        public = []
        for row in rows:
            identifier, name = row["sandbox_id"], row.get("agent_name")
            if not SANDBOX_ID.fullmatch(identifier):
                raise ValueError("Unexpected sandbox metadata.")
            item = {"sandbox_id": identifier}
            if selected.operation in ("takeover", "release-control"):
                expected = selected.operation == "takeover"
                if row.get("human_control") is not expected or row.get("control_owner") != ("human" if expected else "agent"):
                    raise ValueError("Unexpected sandbox control result.")
                item.update(human_control=expected, control_owner=row["control_owner"])
            elif selected.operation == "dispose":
                if row.get("status") != "disposed":
                    raise ValueError("Unexpected sandbox deletion result.")
                item["status"] = "disposed"
                if row.get("cleanup_pending") is True:
                    item["cleanup_pending"] = True
            else:
                if not isinstance(name, str):
                    raise ValueError("Unexpected sandbox metadata.")
                item["agent_name"] = name
                for key in ("sandbox_name", "created_at", "last_used_at"):
                    if key in row:
                        if row[key] is not None and not isinstance(row[key], str):
                            raise ValueError("Unexpected sandbox identity metadata.")
                        item[key] = row[key]
                if row.get("status") in ("not_created", "running", "stopped"):
                    item["status"] = row["status"]
            if selected.operation == "show" and selected.include_token:
                token = row["sandbox_token"]
                if not SANDBOX_TOKEN.fullmatch(token):
                    raise ValueError("Unexpected sandbox credential.")
                item["sandbox_token"] = token
            public.append(item)
        print(json.dumps({"sandboxes": public} if selected.operation == "list" else public[0],
                         ensure_ascii=False, indent=2))
    except (OSError, subprocess.SubprocessError, ValueError, TypeError, KeyError):
        # Never echo raw child output: a capability may be present.
        parser.exit(1, "Sandbox command did not complete. Check the profile, capacity and sandbox UUID.\n")
    return 0


def main():
    os.umask(0o077)
    p=argparse.ArgumentParser(add_help=False)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--unit", default="rpa-sandbox")
    # The installed launcher provides this fixed prefix. Do not parse --root or
    # --unit again from user-supplied subcommand arguments.
    argv = sys.argv[1:]
    if len(argv) < 2 or argv[0] != "--root":
        p.error("Start with the installed rpa-sandbox launcher.")
    length = 4 if argv[2:3] == ["--unit"] else 2
    args = p.parse_args(argv[:length])
    cmd = argv[length:]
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
    if cmd[:1] == ["sandbox"]:
        return manage_sandbox(root/"config/gateway.json", cmd[1:])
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
