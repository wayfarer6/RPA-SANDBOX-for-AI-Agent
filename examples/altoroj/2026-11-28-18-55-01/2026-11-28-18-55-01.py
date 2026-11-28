import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bank import run

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host")
    parser.add_argument("--port", type=int)
    args, _ = parser.parse_known_args()
    # The pipeline runner may pass its generic VNC defaults. Its dedicated lab
    # desktop is configured independently from an interactive recorder session.
    if os.environ.get("ALTORO_OPEN_DESKTOP") == "1":
        run("login", args.host, args.port)
    else:
        run("login")
