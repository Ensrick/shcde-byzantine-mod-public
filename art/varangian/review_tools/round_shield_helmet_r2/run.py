"""Run static review stages in a task-owned environment."""
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[3]/'_work/varangian/round_shield_helmet_r2'
scratch = WORK/'tmp'
scratch.mkdir(parents=True,exist_ok=True)
env = dict(os.environ,TEMP=str(scratch),TMP=str(scratch),PYTHONDONTWRITEBYTECODE='1')
for stage in sys.argv[1:]:
    assert stage in ('probe','prepare','render','sheet','verify')
    command = ([sys.executable,'-B'] if stage in ('prepare','sheet') else
               ['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe','--background',
                '--factory-startup','--threads','4','--python-exit-code','1','--python'])
    with (WORK/f'{stage}.log').open('xb') as log:
        print('Starting',stage,flush=True)
        subprocess.run(command+[str(HERE/f'{stage}.py')],check=True,env=env,stdout=log,
                       stderr=subprocess.STDOUT,
                       creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
