"""Bounded, logged native exports. Canonical geometry precedes paint variants."""
import argparse,concurrent.futures,hashlib,json,subprocess,time
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2]
ap=argparse.ArgumentParser();ap.add_argument('--run',default='render_run2');ap.add_argument('--workers',type=int,default=2);a=ap.parse_args();assert 1<=a.workers<=3
data=json.loads((H/'inputs.json').read_bytes());OUT=Path(data['external_out']);logs=OUT/a.run;logs.mkdir(exist_ok=True)
BLENDER='C:/Program Files/Blender Foundation/Blender 4.4/blender.exe'
commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
for p in H.glob('*'):
 if p.is_file() and p.suffix in ('.py','.json','.cs','.csproj','.md'):
  tracked=subprocess.check_output(['git','show',commit+':'+p.relative_to(ROOT).as_posix()],cwd=ROOT)
  assert tracked.replace(b'\r\n',b'\n')==p.read_bytes().replace(b'\r\n',b'\n'),p
record={'source_commit':commit,'started_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'jobs':[]}
def job(item):
 kind,pattern,beard=item;name=f'{kind}_{pattern}_{beard}';log=logs/(name+'.log');assert not log.exists(),log
 cmd=[BLENDER,'-b','--factory-startup','-t','2','--python-exit-code','1','-P',str(H/('render_'+kind+'.py')),'--','--pattern',pattern,'--beard',beard]
 if kind=='body':cmd+=['--blocks',*json.loads((H/'sprite_config.json').read_bytes())['blocks'],'--resume']
 start=time.time();print('START',name,flush=True)
 with log.open('wb') as f:result=subprocess.run(cmd,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
 return {'job':name,'exit':result.returncode,'seconds':round(time.time()-start,1),'log':str(log),'log_sha256':hashlib.sha256(log.read_bytes()).hexdigest()}
def batch(jobs):
 with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as pool:
  for result in pool.map(job,jobs):
   record['jobs'].append(result);(OUT/'render_progress.json').write_text(json.dumps(record,indent=2)+'\n');print('DONE',result,flush=True)
   assert result['exit']==0,result
def missing(jobs):
 for k,p,b in jobs:
  if k=='dig' and p=='scalloped_star':continue # separate final canonical exporter owns these paths
  raw=OUT/'render'/p/b/'raw';groups=['dig_private'] if k=='dig' else list(json.loads((H/'sprite_config.json').read_bytes())['blocks'])
  if (k=='body' and not (raw.parent/'body_export_complete.json').exists()) or not all((raw/g/'frames.json').exists() for g in groups):yield k,p,b
proof=OUT/'geometry_equivalence.json'
if proof.exists() and json.loads(proof.read_bytes())['passed']:
 import sys
 subprocess.run([sys.executable,str(H/'prepare_geometry_cache.py'),'--partial'],cwd=ROOT,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
batch(list(missing([('body','scalloped_star',b) for b in data['beards']]+[('dig','scalloped_star',b) for b in data['beards']])))
if proof.exists() and json.loads(proof.read_bytes())['passed']:
 subprocess.run([sys.executable,str(H/'prepare_geometry_cache.py')],cwd=ROOT,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
batch(list(missing([(k,p,b) for p in data['patterns'] if p!='scalloped_star' for b in data['beards'] for k in ('body','dig')])))
record['complete']=True;(OUT/'render_progress.json').write_text(json.dumps(record,indent=2)+'\n');print('ALL NATIVE EXPORTS COMPLETE',flush=True)
