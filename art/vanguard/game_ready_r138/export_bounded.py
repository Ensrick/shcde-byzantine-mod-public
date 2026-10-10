"""Complete frozen exports with owned-child bounds instead of a fixed20GiB wait.

No source/model edits, game writes, foreign process stops, or automatic install.
Use the original source/completion checks, renderer and finisher contracts.
"""
import argparse,ast,datetime,hashlib,json,subprocess,sys,time
import concurrent.futures,threading
from pathlib import Path
from PIL import Image
import commit_budget
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path.insert(0,str(H.parent/'game_ready_r135'));import resources
ap=argparse.ArgumentParser();ap.add_argument('--plan',type=Path,required=True)
ap.add_argument('--triangle',action='store_true');ap.add_argument('--workers',type=int,choices=[1,2,4],default=4)
ap.add_argument('--private-gib',type=float,choices=[6.5,8,10],default=8);a=ap.parse_args()
plan=json.loads(a.plan.read_text());O=Path(plan['output'])
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
provider=H.parent/'game_ready_r135/resume_pattern_banks.py'
assert sha(provider)=='fc28f60e01638dcd953c5673a0d2926c6498aaa1dc161fe0286677fa196aa0d7'
tree=ast.parse(provider.read_text())
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in {'inputs','complete'}],type_ignores=[]),str(provider),'exec'),globals())
assert json.loads((O/'native_facing.json').read_text())['passed']
proof=json.loads(Path('C:/CodexArtWork/vanguard-r138-dig-original-full-watchdog/run.json').read_text())
assert proof['exit']==0 and proof['stoppedReason'] is None and proof['peakPrivateBytes']<10*2**30
gate=threading.Lock();active={};stop=threading.Event()
def acquire_budget(job,cap):
 while True:
  if stop.is_set():raise RuntimeError('Export stopped after a retained unexpected failure')
  with gate:
   state=resources.snapshot(O)
   if len(active)<2 and state['availableCommitBytes']>=commit_budget.required(cap,active,time.monotonic()) and state['diskFreeBytes']>=8*2**30:
    active[job]=cap;return
  time.sleep(15)
def export(group,pattern):
 inputs(group)
 key=pattern['key'];raw=O/'raw'/key/group['name'];done=O/'frames'/key/group['name']
 if complete(done,group,True):print('REUSED',group['name'],key,flush=True);return
 cap_gib=a.private_gib
 while not complete(raw,group):
  for f in raw.glob('*.png'):
   with Image.open(f) as im:im.verify()
  stamp=datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
  job=O/'bounded_jobs'/f"{group['name']}_{key}_{stamp}"
  acquire_budget(job,cap_gib*2**30)
  try:
   inputs(group)
   renderer=H/('render_triangle.py' if a.triangle else 'render_dig_optional.py')
   print('START',group['name'],key,flush=True)
   command=[sys.executable,'-X','utf8',str(H/'bounded_blender.py'),'--private-gib',str(cap_gib),'--out',str(job),'--script',str(renderer),'--','--plan',str(a.plan),'--group',group['name'],'--patterns',key]
   result=subprocess.run(command,cwd=R)
  finally:
   with gate:del active[job]
  if result.returncode:
   rec=json.loads((job/'run.json').read_text());tail=(job/'native.log').read_text(errors='replace')[-16000:]
   if rec['stoppedReason']=='Owned child private-memory cap' and cap_gib<10:cap_gib=8 if cap_gib<8 else 10
   else:assert rec['stoppedReason']=='Remaining commit reserve' or 'RuntimeError: RESOURCE GATE refuses new work:' in tail,('Unexpected failure retained; stop',job)
   print('RESOURCE retry; owned partial files/log retained',job,flush=True);continue
  assert complete(raw,group)
 result=subprocess.run([sys.executable,'-X','utf8',str(H/'finish_isolated.py'),'--raw',str(raw.parent),'--out',str(done.parent),'--groups',group['name']],cwd=R)
 assert result.returncode==0 and complete(done,group,True)
 print('COMPLETE',group['name'],key,flush=True)
def guarded(group,pattern):
 try:export(group,pattern)
 except BaseException:
  stop.set();raise
with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as pool:
 tasks=[pool.submit(guarded,g,p) for g in plan['groups'] for p in plan['patterns']]
 for task in concurrent.futures.as_completed(tasks):task.result()
assert all(complete(O/'frames'/p['key']/g['name'],g,True) for g in plan['groups'] for p in plan['patterns'])
print('ALL FROZEN BANKS COMPLETE. NO INSTALL.',flush=True)
