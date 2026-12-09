"""Run Varangian source checks and native export with a private scratch directory."""
import os
from pathlib import Path
import subprocess
import sys

from sources import HERE, WORK

blender = 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe'
stage = sys.argv[1]
assert stage in ('inventory','render')
scratch = WORK/'tmp'
scratch.mkdir(parents=True,exist_ok=True)
env = dict(os.environ,TEMP=str(scratch),TMP=str(scratch),PYTHONDONTWRITEBYTECODE='1',
           OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
with (WORK/f'{stage}.log').open('ab') as log:
    if stage == 'render':
        output = Path(sys.argv[sys.argv.index('--out') + 1]).resolve()
        if not output.is_relative_to(WORK):
            raise ValueError('Render output must be under the owned staging directory')
    subprocess.run([blender,'--background','--factory-startup','--threads','4','--python-exit-code','1',
                    '--python',str(HERE/f'{stage}.py'),'--',*sys.argv[2:]],check=True,env=env,timeout=900,
                    stdout=log,stderr=subprocess.STDOUT,
                    creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
