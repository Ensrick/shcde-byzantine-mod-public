"""One hidden headless Blender worker at a time; stop on any failed receipt."""
import subprocess,sys,json,time
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
blender=Path('C:/Program Files/Blender Foundation/Blender 4.4/blender.exe')
jobs=[('semantic',O/'semantic_probe.py',O/'_work/semantic/moving_aim_0/frames.json'),('standing',O/'render_standing_pilot.py',O/'_work/standing_pilot/standing_aim_3/frames.json')]
for name,script,receipt in jobs:
 assert not receipt.exists(),'Do not overwrite a completed frozen pilot'
 with (O/'_work'/(name+'.log')).open('w',encoding='utf8') as log:
  subprocess.run([str(blender),'-b','-t','2','--python-exit-code','13','--python',str(script)],cwd=R,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=900,creationflags=0x08000000)
 m=json.loads(receipt.read_bytes());assert m['input_sha256'] and not m['complete'];print('COMPLETE',name,len(m['frames']),flush=True)
