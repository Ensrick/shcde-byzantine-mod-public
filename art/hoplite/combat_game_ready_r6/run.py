"""Three bounded headless OptiX workers, canonical geometry first."""
from pathlib import Path
import json,subprocess
from concurrent.futures import ThreadPoolExecutor,as_completed
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
frozen=json.loads((HERE/'inputs.json').read_text(encoding='utf-8'))
blocks=[f'attack_{k}_{p}' for k in frozen['variants'] for p in frozen['pitch_order']]
def render(pair):
 pattern,beard=pair;folder=HERE/'out'/pattern/beard;folder.mkdir(parents=True,exist_ok=True)
 cmd=['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe','--background','--factory-startup','-t','2','--python-exit-code','1','--python',str(HERE/'render.py'),'--','--pattern',pattern,'--beard',beard,'--blocks',*blocks,'--resume']
 with (folder/'render.log').open('w',encoding='utf-8') as log:r=subprocess.run(cmd,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
 assert r.returncode==0,(pair,'see render.log')
 print('RENDERED',pattern,beard,flush=True)
with ThreadPoolExecutor(3) as pool:
 for f in as_completed([pool.submit(render,('scalloped_star',b)) for b in frozen['beards']]):f.result()
 for f in as_completed([pool.submit(render,(p,b)) for p in frozen['patterns'] if p!='scalloped_star' for b in frozen['beards']]):f.result()
print('ALL 32256 ATTACK FRAMES RENDERED',flush=True)
