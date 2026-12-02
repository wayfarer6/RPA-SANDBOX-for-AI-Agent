"""Compatibility entry point for the shared workspace container controller."""
from pathlib import Path
import argparse
import sys

here = Path(__file__).resolve().parent
server = here.parent / "server"
if not server.exists():
    server = here.parents[2] / "integrations/rpa-mcp"
sys.path.insert(0, str(server))
from sandbox_runtime import manage


def compose(workspace, mode="cpu", stop=False, *, engine="docker", device_id=None):
    return manage(workspace, "stop" if stop else "start", engine, mode, connection=True, device_id=device_id)



def main(engine):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("--mode", choices=("cpu", "mesa", "nvidia"), default="cpu")
    parser.add_argument("--stop", action="store_true")
    parser.add_argument("--device-id")
    args = parser.parse_args()
    print(manage(args.workspace, "stop" if args.stop else "start", engine, args.mode, device_id=args.device_id))


if __name__ == "__main__":
    main("docker")
