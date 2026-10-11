import argparse,subprocess,sys,json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).resolve().parent;ROOT=H.parents[2]
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--blender',required=True);a=p.parse_args()
import importlib.util
gp=ROOT/'art/sentinel/review/dig_belt_axe_r81/export_gate.py';sp=importlib.util.spec_from_file_location('axe_gate',gp);gate=importlib.util.module_from_spec(sp);sp.loader.exec_module(gate);gate.validate()
base=json.loads((a.out/'baseline/baseline.json').read_text());scene=ROOT/base['approved_scene']['path']
def run(cmd,log):
 with log.open('w') as f:r=subprocess.run([str(x) for x in cmd],stdout=f,stderr=subprocess.STDOUT,cwd=ROOT)
 assert r.returncode==0,(log,r.returncode)
futures=[]
with ThreadPoolExecutor(max_workers=2) as pool:
 for pattern in range(1,8):
  dest=a.out/f'pattern_{pattern}';dest.mkdir(exist_ok=True)
  raw=dest/'raw/dig/frames.json';finished=dest/'finished/dig/frames.json'
  if not raw.exists():run([a.blender,'--background','--factory-startup','--threads','6','--python-exit-code','1',scene,'--python',H/'render.py','--','--baseline',a.out/'baseline','--out',dest,'--pattern',pattern,'--bounded'],dest/'render.log')
  if not finished.exists():futures.append(pool.submit(run,[sys.executable,ROOT/'art/hoplite/sprites/finish_sprites.py','--raw',dest/'raw','--out',dest/'finished','--groups','dig'],dest/'finish.log'))
  (a.out/'progress.json').write_text(json.dumps({'rendered_pattern':pattern,'of':7})+'\n');print('R82_PATTERN_RENDERED',pattern,flush=True)
 for f in futures:f.result()
for pattern in range(1,8):assert (a.out/f'pattern_{pattern}/finished/dig/frames.json').exists()
print('R82_EXPORT_COMPLETE',flush=True)
