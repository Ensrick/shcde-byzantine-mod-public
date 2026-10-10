"""One memory-gated headless worker, verified resume, immediate failure stop."""
import argparse,json,subprocess,sys,hashlib
from pathlib import Path
from PIL import Image
import resources
H=Path(__file__).resolve().parent;R=H.parents[2]
ap=argparse.ArgumentParser();ap.add_argument('--plan',type=Path,required=True);ap.add_argument('--blender',required=True);a=ap.parse_args();plan=json.loads(a.plan.read_text(encoding='utf-8'));O=Path(plan['output']);logs=O/'logs';logs.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for path,digest in plan['script_hashes'].items():assert sha(R/path)==digest,('provider changed',path)
def work(g):
 assert sha(g['scene'])==g['sha256'].lower(),('source scene changed',g['name'])
 resources.require(O)
 def finished(p):
  folder=O/'frames'/p['key']/g['name'];receipt=folder/'frames.json'
  if not receipt.exists():return False
  record=json.loads(receipt.read_text(encoding='utf-8'))
  if record['source']!=g or len(record['frames'])!=len(g['samples'])*8:return False
  assert json.loads((folder/'clipping.json').read_text(encoding='utf-8'))==[]
  for row in record['frames']:
   assert row['team_on_shadow_only']==0 and row['shadow_only_pixels']>0
   for k in ('image','mask'):
    with Image.open(folder/row[k]) as im:im.verify()
  return True
 if all(finished(p) for p in plan['patterns']):return g['name']+' (verified complete, reused)'
 complete=True
 for p in plan['patterns']:
  folder=O/'raw'/p['key']/g['name'];receipt=folder/'frames.json'
  if not receipt.exists():complete=False;break
  record=json.loads(receipt.read_text(encoding='utf-8'))
  if record['source']!=g or len(record['frames'])!=len(g['samples'])*8:complete=False;break
  for row in record['frames']:
   for k in ('image','raw_mask'):
    with Image.open(folder/row[k]) as im:im.verify()
   if not (folder/row['shadow']).exists():complete=False;break
 if not complete:
  with (logs/(g['name']+'_render.log')).open('a',encoding='utf-8') as log:
   r=subprocess.run([a.blender,'--factory-startup','-b','-t','2','--python-exit-code','1','--python',str(H/'render.py'),'--','--plan',str(a.plan),'--group',g['name']],cwd=R,stdout=log,stderr=subprocess.STDOUT)
  assert r.returncode==0,('render failed',g['name'])
 else:print('REUSED complete verified raw',g['name'],flush=True)
 assert json.loads((O/'coverage_equivalence.json').read_text(encoding='utf-8'))['passed'],'coverage equivalence required'
 for p in plan['patterns']:
  if finished(p):continue
  with (logs/(p['key']+'_'+g['name']+'_finish.log')).open('w',encoding='utf-8') as log:
   r=subprocess.run([sys.executable,'-X','utf8',str(H/'finish.py'),'--raw',str(O/'raw'/p['key']),'--out',str(O/'frames'/p['key']),'--groups',g['name']],cwd=R,stdout=log,stderr=subprocess.STDOUT)
  assert r.returncode==0,('finish failed',p['key'],g['name'])
 return g['name']
for g in plan['groups']:
 print('START',g['name'],resources.snapshot(O),flush=True)
 try:result=work(g)
 except BaseException as error:
  (O/'failure.json').write_text(json.dumps({'group':g['name'],'error':str(error),'resource':resources.snapshot(O)},indent=2)+'\n',encoding='utf-8')
  raise
 print('EXPORTED',result,flush=True)
print('ALL12 GROUPS9 PATTERNS EXPORTED',flush=True)
