"""Keep all review processes in the task-owned scratch directory."""
import os
import subprocess
import sys

from common import TOOLS, WORK

WORK.mkdir(parents=True,exist_ok=True)
scratch = WORK/'tmp'
scratch.mkdir(exist_ok=True)
env = dict(os.environ,TEMP=str(scratch),TMP=str(scratch),PYTHONDONTWRITEBYTECODE='1')
for phase in sys.argv[1:]:
    assert phase in ('textures','render','sheet')
    if phase == 'render':
        program = ['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe','--background',
                   '--factory-startup','--threads','4','--python-exit-code','1','--python']
    else:
        program = [sys.executable,'-B']
    with (WORK/f'{phase}.log').open('xb') as log:
        print('Starting',phase,flush=True)
        subprocess.run(program+[str(TOOLS/f'{phase}.py')],check=True,env=env,stdout=log,
                       stderr=subprocess.STDOUT,
                       creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
