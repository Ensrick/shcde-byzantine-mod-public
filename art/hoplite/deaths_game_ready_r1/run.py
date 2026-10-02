"""Bounded headless render queue for only the two approved death blocks."""
from pathlib import Path
import sys,json,subprocess
from concurrent.futures import ThreadPoolExecutor,as_completed
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
frozen=json.loads((HERE/'inputs.json').read_text())
def render(pair):
 pattern,beard=pair;folder=HERE/'out'/pattern/beard;folder.mkdir(parents=True,exist_ok=True)
 cmd=['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe','--background','--factory-startup','-t','2',
 '--python-exit-code','1','--python',str(HERE/'render.py'),'--','--pattern',pattern,'--beard',beard,
 '--blocks','death_back_arrow','death_forward','--resume']
 with (folder/'render.log').open('w') as log:
  r=subprocess.run(cmd,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
 assert r.returncode==0,(pair,'see render.log')
 print('RENDERED',pattern,beard,flush=True)
canonical=[('scalloped_star',b) for b in frozen['beards']]
others=[(p,b) for p in frozen['patterns'] if p!='scalloped_star' for b in frozen['beards']]
with ThreadPoolExecutor(3) as pool:
 for f in as_completed([pool.submit(render,p) for p in canonical]):f.result()
 for f in as_completed([pool.submit(render,p) for p in others]):f.result()
print('ALL 5376 UNIQUE DEATH FRAMES RENDERED',flush=True)
