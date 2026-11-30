"""Manage operator-owned VPS gateway config without printing bearer tokens."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import tempfile
from gateway import load_config
from urllib.parse import urlsplit

SLUG=re.compile(r"[a-z][a-z0-9-]{0,31}\Z")


def slug(value):
    if not SLUG.fullmatch(value):
        raise argparse.ArgumentTypeError("use lowercase letters, digits and hyphens")
    return value


def write_config(path, config):
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as f:
        json.dump(config, f, indent=2)
        f.write("\n")
    try:
        os.replace(f.name, path)
    finally:
        Path(f.name).unlink(missing_ok=True)


def main():
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", required=True, type=Path)
    sub=p.add_subparsers(dest="command", required=True)
    q=sub.add_parser("add-environment")
    q.add_argument("name", type=slug)
    q=sub.add_parser("add-isolated-environment")
    q.add_argument("name", type=slug)
    q.add_argument("--engine", choices=("docker", "podman"), default="docker")
    q.add_argument("--limit", type=int, choices=range(1, 129), metavar="1-128", default=8)
    q.add_argument("--allow-replay", action="store_true")
    q=sub.add_parser("add-token")
    q.add_argument("name", type=slug)
    q.add_argument("environments", type=slug, nargs="+")
    q=sub.add_parser("revoke-token")
    q.add_argument("name", type=slug)
    q=sub.add_parser("allow-origin")
    q.add_argument("origin")
    args=p.parse_args()
    config_file=args.config
    if config_file.is_symlink() or not config_file.is_file() or config_file.stat().st_mode & 0o077:
        p.error("Expected a private regular configuration file.")
    with (config_file.parent/".manage.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        config=json.loads(config_file.read_text())
        if args.command=="add-environment":
            if args.name in config["environments"]:
                p.error("Environment already exists.")
            root=config_file.parent.parent
            workspace=root/"workspaces"/args.name
            recordings=root/"recordings"/args.name
            workspace.mkdir(parents=True, exist_ok=True)
            recordings.mkdir(parents=True, exist_ok=True)
            config["environments"][args.name]={"workspace":str(workspace),"recordings":str(recordings)}
            write_config(config_file,config)
        elif args.command=="add-isolated-environment":
            if args.name in config["environments"]:
                p.error("Environment already exists.")
            if not Path(config["bundle"], "server", "isolated.py").is_file():
                p.error("Install an isolated-mode-capable MCPB before configuring this environment.")
            data_root=config_file.resolve().parent.parent/"isolated"
            if data_root.is_symlink():
                p.error("Isolated data parent must not be a symlink.")
            data_root.mkdir(mode=0o700, exist_ok=True)
            directory=data_root/args.name
            try:
                directory.mkdir(mode=0o700)
            except FileExistsError:
                p.error("Isolated environment directory already exists; no configuration was changed.")
            config["environments"][args.name]={
                "isolated_root":str(directory), "isolated_engine":args.engine,
                "isolated_limit":args.limit, "allow_replay":args.allow_replay,
            }
            try:
                # Validate the exact candidate, including overlap with legacy workspaces.
                with tempfile.TemporaryDirectory(dir=config_file.parent) as temporary:
                    candidate=Path(temporary)/"gateway.json"
                    write_config(candidate,config)
                    load_config(candidate)
                write_config(config_file,config)
            except BaseException:
                directory.rmdir()
                raise
        elif args.command=="add-token":
            if args.name in config["tokens"] or not set(args.environments)<=config["environments"].keys():
                p.error("Token name already exists or an environment is unknown.")
            token=secrets.token_urlsafe(32)
            token_path=config_file.parent/(args.name+".token")
            with token_path.open("x") as f:
                f.write(token+"\n")
            config["tokens"][args.name]={
                "sha256":hashlib.sha256(token.encode()).hexdigest(),
                "environments":sorted(set(args.environments)),
            }
            try:
                write_config(config_file,config)
            except BaseException:
                token_path.unlink(missing_ok=True)
                raise
            print(f"Token stored at {token_path} (not printed).")
        elif args.command=="revoke-token":
            if args.name not in config["tokens"] or len(config["tokens"])<=1:
                p.error("Unknown token or the only configured token.")
            del config["tokens"][args.name]
            write_config(config_file,config)
            (config_file.parent/(args.name+".token")).unlink(missing_ok=True)
        else:
            url=urlsplit(args.origin)
            if url.scheme!="https" or not url.hostname or url.username or url.password or url.path or url.query or url.fragment:
                p.error("Use an exact HTTPS origin with no path, query, fragment or credentials.")
            config["allowed_origins"]=sorted(set(config["allowed_origins"]+[args.origin]))
            write_config(config_file,config)
    print("Configuration saved. Restart the gateway to apply changes.")


if __name__=="__main__":
    main()
