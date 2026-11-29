"""Stage the same desktop resources for every installer."""
from pathlib import Path
from shutil import copy2, copytree, ignore_patterns
import sys

root = Path(__file__).resolve().parents[2]
target = Path(sys.argv[1])
server = target / "server"
server.mkdir(parents=True)
for source in [*(root / "desktop").glob("*.py"), *(root / name for name in
               ("requirements.txt", "LICENSE", "THIRD_PARTY_NOTICES.md"))]:
    copy2(source, target)
for source in [*(root / "integrations/rpa-mcp").glob("*.py"),
               *(root / "sample-rpa" / name for name in ("gui_recorder-v7.py", "apple_vision.py", "apple_vision.swift"))]:
    copy2(source, server)
copytree(root / "integrations/rpa-mcp/multiview_assets", server / "multiview_assets")
copy2(root / "requirements.txt", server / "requirements.txt")
copy2(root / "integrations/rpa-mcp/media/icon.png", target / "icon.png")
copytree(root / "integrations/rpa-mcp/skills", target / "skills")
copytree(root / "desktop/collections", target / "collections")
copytree(root / "test_environment/Container/ubuntu", target / "ubuntu", ignore=ignore_patterns("__pycache__", "*.pyc"))

copytree(root / "test_environment/Container/ubuntu", server / "sandbox", ignore=ignore_patterns("__pycache__", "*.pyc"))
