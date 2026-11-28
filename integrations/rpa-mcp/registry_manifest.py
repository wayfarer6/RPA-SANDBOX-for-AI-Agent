"""Generate registry metadata for an exact pair of release assets."""

import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile


def archive_json(path, member):
    with ZipFile(path) as archive:
        return json.loads(archive.read(member))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag", help="GitHub release tag matching the VSIX version")
    parser.add_argument("--dist", type=Path, default=Path("dist"))
    parser.add_argument("--template", type=Path, default=Path("server.json"))
    args = parser.parse_args()

    vsix = archive_json(args.dist / "rpa-sandbox.vsix", "extension/package.json")
    if args.tag != "v" + vsix["version"]:
        parser.error(f"The release tag must be v{vsix['version']}.")
    bundle = args.dist / "rpa-sandbox.mcpb"
    manifest = json.loads(args.template.read_text(encoding="utf-8"))
    mcpb = archive_json(bundle, "manifest.json")
    repository = manifest["repository"]["url"].rstrip("/").removesuffix(".git")
    for label, package_manifest in (("VSIX", vsix), ("MCPB", mcpb)):
        source = package_manifest.get("repository", {})
        if not isinstance(source, dict) or source.get("type") != "git":
            parser.error(f"{label} must declare a Git repository.")
        if source.get("url", "").rstrip("/").removesuffix(".git") != repository:
            parser.error(f"{label} repository must match {repository}.")
    manifest["version"] = mcpb["version"]
    package = manifest["packages"][0]
    package["identifier"] = f"{manifest['repository']['url']}/releases/download/{args.tag}/{bundle.name}"
    package["fileSha256"] = hashlib.sha256(bundle.read_bytes()).hexdigest()
    (args.dist / "server.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
