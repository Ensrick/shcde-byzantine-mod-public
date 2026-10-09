"""Bounded two-process headless exporter/finisher; preserves error logs and aborts failures."""
import argparse,json,subprocess,sys,time,concurrent.futures
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2]
ap=argparse.ArgumentParser();ap.add_argument('--plan',type=Path,required=True);ap.add_argument('--blender',required=True);a=ap.parse_args();plan=json.loads(a.plan.read_text(encoding='utf-8'));O=Path(plan['output']);logs=O/'logs';logs.mkdir(exist_ok=True)
def work(g):
 with (logs/(g['name']+'_render.log')).open('w',encoding='utf-8') as log:
  r=subprocess.run([a.blender,'--factory-startup','-b','-t','2','--python-exit-code','1','--python',str(H/'render.py'),'--','--plan',str(a.plan),'--group',g['name']],cwd=R,stdout=log,stderr=subprocess.STDOUT)
 assert r.returncode==0,('render failed',g['name'])
 for p in plan['patterns']:
  with (logs/(p['key']+'_'+g['name']+'_finish.log')).open('w',encoding='utf-8') as log:
   r=subprocess.run([sys.executable,'-X','utf8',str(R/'art/hoplite/sprites/finish_sprites.py'),'--raw',str(O/'raw'/p['key']),'--out',str(O/'frames'/p['key']),'--groups',g['name']],cwd=R,stdout=log,stderr=subprocess.STDOUT)
  assert r.returncode==0,('finish failed',p['key'],g['name'])
 return g['name']
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
 tasks=[pool.submit(work,g) for g in plan['groups']]
 for job in concurrent.futures.as_completed(tasks):print('EXPORTED',job.result(),flush=True)
print('ALL12 GROUPS9 PATTERNS EXPORTED',flush=True)
