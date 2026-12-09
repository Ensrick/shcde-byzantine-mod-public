import os
import subprocess
import sys

from common import TOOLS, WORK


WORK.mkdir(parents=True, exist_ok=True)
scratch = WORK / 'tmp'
scratch.mkdir(exist_ok=True)
env = dict(os.environ, TEMP=str(scratch), TMP=str(scratch), PYTHONDONTWRITEBYTECODE='1',
           OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')
query = 'Get-CimInstance Win32_Process -Filter "Name=\'blender.exe\'" | Select-Object CommandLine | ConvertTo-Json -Compress'
active = subprocess.check_output(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', query], text=True)
assert str(TOOLS).lower().replace('\\', '') not in active.lower().replace('\\', '')
for stage in sys.argv[1:]:
    if stage in ('prepare', 'package'):
        command = [sys.executable, '-B', str(TOOLS / 'reuse_media.py'), stage]
    elif stage == 'fit':
        command = [sys.executable, '-B', str(TOOLS / 'physics_stages.py'), stage]
    else:
        physics_stages = ('simulate', 'build', 'cloth', 'blood', 'verify')
        if stage == 'encode':
            script = TOOLS / 'reuse_media.py'
        elif stage in physics_stages:
            script = TOOLS / 'physics_stages.py'
        else:
            script = TOOLS / f'{stage}.py'
        command = ['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe', '--background',
                   '--factory-startup', '--threads', '4', '--python-exit-code', '1', '--python',
                   str(script)]
        if stage == 'encode' or stage in physics_stages:
            command.extend(('--', stage))
    with (WORK / f'{stage}.log').open('xb') as log:
        print('Starting', stage, flush=True)
        subprocess.run(command, check=True, env=env, stdout=log, stderr=subprocess.STDOUT,
                       creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
    print('Finished', stage, flush=True)
