"""Resume actual R135 banks using measured, owned-child memory bounds.

Original providers and their20GiB controller are unchanged. This new route
uses the128-facing-pair equivalent scene-only loader ONLY for passing_cut.
Cheer executes the unchanged original renderer. Watchdog always reserves3GiB.
All other banks must already be complete; no unmeasured source is attempted.
"""
import argparse,ast,datetime,json,subprocess,sys,time
from pathlib import Path
import hashlib
from PIL import Image
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path.insert(0,str(H.parent/'game_ready_r135'));import resources
ap=argparse.ArgumentParser();ap.add_argument('--plan',type=Path,required=True)
a=ap.parse_args();plan=json.loads(a.plan.read_text());O=Path(plan['output'])
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
# Reuse exact original completion/source checks, without executing its CLI.
provider=H.parent/'game_ready_r135/resume_pattern_banks.py'
tree=ast.parse(provider.read_text());names={'inputs','complete'}
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names],type_ignores=[]),str(provider),'exec'),globals())
proof=Path('C:/CodexArtWork/vanguard-r138-render-equivalence_full/equivalence_bounded.json')
p=json.loads(proof.read_text());assert p['passed'] and p['actualBeautyAndMaskPairs']==128 and p['alphaAndMasksIdentical']
assert json.loads(Path('C:/CodexArtWork/vanguard-r138-render-equivalence-watchdog_full/run.json').read_text())['exit']==0
assert json.loads(Path('C:/CodexArtWork/vanguard-r138-cheer-original_full_watchdog/run.json').read_text())['exit']==0
def wait(commit):
 stable=0
 while stable<3:
  s=resources.snapshot(O);stable=stable+1 if s['availableCommitBytes']>=commit and s['diskFreeBytes']>=4*2**30 else 0
  print('CAPACITY',s,'stable',stable,flush=True);time.sleep(10 if stable else 30)
for group in plan['groups']:
 inputs(group)
 for pattern in plan['patterns']:
  key=pattern['key'];raw=O/'raw'/key/group['name'];done=O/'frames'/key/group['name']
  if complete(done,group,True):print('REUSED finished',group['name'],key,flush=True);continue
  assert group['name'] in ('passing_cut','cheer'),('Unmeasured source',group['name'])
  while not complete(raw,group):
   for f in raw.glob('*.png'):
    with Image.open(f) as im:im.verify()
   wait((12 if group['name']=='passing_cut' else 16)*2**30);inputs(group)
   stamp=datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f');job=O/'bounded_r138'/f"{group['name']}_{key}_{stamp}"
   renderer=H/'render_scene_only.py' if group['name']=='passing_cut' else H.parent/'game_ready_r135/render.py'
   command=[sys.executable,'-X','utf8',str(H/'bounded_blender.py'),'--private-gib','6' if group['name']=='passing_cut' else '10','--out',str(job),'--script',str(renderer),'--','--plan',str(a.plan),'--group',group['name'],'--patterns',key]
   print('START',group['name'],key,job,flush=True)
   result=subprocess.run(command,cwd=R)
   if result.returncode:
    rec=json.loads((job/'run.json').read_text());tail=(job/'native.log').read_text(errors='replace')[-16000:]
    resource_only=rec['stoppedReason']=='Remaining commit reserve' or 'RuntimeError: RESOURCE GATE refuses new work:' in tail
    assert resource_only,('Unexpected failure; frozen own log/receipt',job)
    print('RESOURCE WAIT; retained partial bank/log',job,flush=True);continue
   assert complete(raw,group)
  inputs(group)
  print('FINISH',group['name'],key,flush=True)
  result=subprocess.run([sys.executable,'-X','utf8',str(H.parent/'game_ready_r135/finish.py'),'--raw',str(raw.parent),'--out',str(done.parent),'--groups',group['name']],cwd=R)
  assert result.returncode==0 and complete(done,group,True)
  print('FINISHED',group['name'],key,flush=True)
assert all(complete(O/'frames'/p['key']/g['name'],g,True) for g in plan['groups'] for p in plan['patterns'])
print('ALL108 R135 BANKS EXPORTED; NO INSTALL',flush=True)
