"""Install the local recorder in an isolated Python environment."""
import os
from pathlib import Path
import subprocess
import sys
import venv

base = Path(__file__).resolve().parent
if not (base / 'bundle/server/server.py').is_file():
    sys.exit('Extract the complete OpenBot recorder ZIP before running setup.')
if sys.version_info < (3, 10):
    sys.exit('Python 3.10 or newer is required.')
env = base / '.venv'
venv.create(env, with_pip=True)
python = env / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
subprocess.run([python, '-m', 'pip', 'install', 'novnc==1.3.0', 'websockify==0.13.0'], check=True)
subprocess.run([python, '-c', 'from novnc import server_path; import websockify'], check=True)
print('OpenBot → Add a custom ACP agent → RPA Recorder')
print('Command    ', python)
print('Arguments  ', '"' + str(base / 'recorder.py') + '"')
print('Check agent → Save')
