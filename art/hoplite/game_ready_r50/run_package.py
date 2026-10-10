"""Bounded finishing as exports complete, without changing render inputs."""
import concurrent.futures,json,subprocess,time,sys
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2];data=json.loads((H/'inputs.json').read_bytes());OUT=Path(data['external_out']);blocks=list(json.loads((H/'sprite_config.json').read_bytes())['blocks'])+['dig_private'];pending={(p,b) for p in data['patterns'] for b in data['beards']};active={};done=[]
def job(pair):
 p,b=pair;log=OUT/f'package_{p}_{b}.log';assert not log.exists()
 with log.open('wb') as f:r=subprocess.run([sys.executable,str(H/'package.py'),'--pattern',p,'--beard',b],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
 return p,b,r.returncode
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
 while pending or active:
  for pair in sorted(pending):
   if len(active)>=2:break
   p,b=pair;raw=OUT/'render'/p/b/'raw'
   if (raw.parent/'body_export_complete.json').exists() and all((raw/g/'frames.json').exists() for g in blocks):
    # Canonical native probes were archived; the final exporter must finish.
    if p=='scalloped_star' and not (OUT/f'canonical_final_dig_{b}.log').exists():continue
    pending.remove(pair);active[pool.submit(job,pair)]=pair;print('FINISH/PACK START',p,b,flush=True)
  for future in list(active):
   if future.done():
    p,b,result=future.result();del active[future];assert result==0,(p,b,result);done.append([p,b]);print('FINISH/PACK DONE',p,b,flush=True)
    (OUT/'package_progress.json').write_text(json.dumps({'complete':done,'remaining':sorted(pending),'active':list(active.values())},indent=2)+'\n',encoding='utf-8')
  if pending or active:time.sleep(10)
subprocess.run([sys.executable,str(H/'package.py'),'--finalize'],cwd=ROOT,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
subprocess.run([sys.executable,str(H/'check.py'),'--package',str(OUT/'package'),'--report',str(OUT/'decoded_checks.json')],cwd=ROOT,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
print('COMPLETE PACKAGE PASSED',flush=True)
