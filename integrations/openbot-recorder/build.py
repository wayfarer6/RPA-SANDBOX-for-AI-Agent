"""Package the released MCPB and ACP front end for OpenBot."""
import hashlib
import json
from pathlib import Path
import sys
import zipfile

src = Path(__file__).resolve().parent
dist = Path(sys.argv[1])
bundle = dist / 'rpa-sandbox.mcpb'
metadata = json.loads((dist / 'server.json').read_text(encoding='utf8'))
if hashlib.sha256(bundle.read_bytes()).hexdigest() != metadata['packages'][0]['fileSha256']:
    sys.exit('MCPB checksum mismatch')
with zipfile.ZipFile(bundle) as mcp, zipfile.ZipFile(
        dist / 'RPA-Recorder-OpenBot.zip', 'w', zipfile.ZIP_DEFLATED) as out:
    for name in mcp.namelist():
        if not name.endswith('/'):
            out.writestr('RPA-Recorder/bundle/' + name, mcp.read(name))
    for name in ('install.py', 'recorder.py', 'README.md'):
        out.write(src / name, 'RPA-Recorder/' + name)
    out.writestr('RPA-Recorder/Install.cmd', '@echo off\r\npy -3 "%~dp0install.py"\r\npause\r\n')
    launcher = zipfile.ZipInfo('RPA-Recorder/Install.command')
    launcher.external_attr = 0o100755 << 16
    out.writestr(launcher, '#!/bin/sh\nexec python3 "$(dirname "$0")/install.py"\n')
