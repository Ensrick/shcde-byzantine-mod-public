"""Append only the owning Mameluke evidence; leave all board statuses intact."""
from pathlib import Path
import sys,json,copy,subprocess
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
commit=sys.argv[1]
S=json.loads((H/'scene_receipt.json').read_text());C=json.loads((H/'saved_checks.json').read_text());M=json.loads((H/'media_receipt.json').read_text())
assert not C['failed_samples'] and C['scene_sha256']==S['sha256']==M['scene_sha256']
assert (H/'visual_review.json').exists() and (H/'archive_receipt.json').exists()
append=f' Author2026-10-09 approves shown R70 ordinary saber/Seljuk-shield native death: Excellent! Next arrow! Exact source scene/GIF hashes in owning design_r70/AUTHOR_APPROVAL_2026-10-09.json; no other loadout/game acceptance inferred. R71 arrow death native review ready at private commit {commit}: same approved ordinary fall with original-sized Border Rider horse arrow fitted to actual front barding. {C["protected_samples_per_scene"]} source/candidate half-phases preserve original actual geometry/rig motion, raw assets/rest/materials/action keys; {C["arrow_samples"]} quarter-phases check arrow entry, actual crossing positions, floor and fixed corpse hold. Real reins collision RED/GREEN retained; long shaft-face classification error corrected using measured intersection positions, not waived equipment contacts. Full three-view native GIF and checked Downloads Mameluke_R71_Arrow_Death_Review.zip in owning design_r71. Author arrow verdict and ordinary lance death coverage remain pending; no sprites/runtime/install/game/desktop.'
p=R/'PROJECT_WORK_ITEMS.json';raw=p.read_text(encoding='utf-8');before=json.loads(raw)
def row(data):
 for parent in data.get('deliverables',data.get('parents',data.get('work_items',[]))):
  for item in parent.get('items',[]):
   if item.get('id')=='X-MAMELUKE-01':return item
 # Resolve arbitrary board container names without assuming or reseeding them.
 def walk(x):
  if isinstance(x,dict):
   if x.get('id')=='X-MAMELUKE-01':return x
   for v in x.values():
    found=walk(v)
    if found is not None:return found
  if isinstance(x,list):
   for v in x:
    found=walk(v)
    if found is not None:return found
 return walk(data)
owned=row(before);assert owned is not None and append not in owned['evidence']
start=raw.index('"id": "X-MAMELUKE-01"');field=raw.index('"evidence": ',start)+len('"evidence": ')
old,length=json.JSONDecoder().raw_decode(raw[field:]);assert old==owned['evidence']
new=raw[:field]+json.dumps(old+append,ensure_ascii=False)+raw[field+length:]
after=json.loads(new);expected=copy.deepcopy(before);row(expected)['evidence']+=append;assert after==expected
assert p.read_text(encoding='utf-8')==raw,'Concurrent board change: refuse overwriting'
p.write_text(new,encoding='utf-8')
with (R/'WORK_LOG.md').open('a',encoding='utf-8') as f:f.write('\n2026-10-09 Sol Mameluke R71 RESULT: '+append.strip()+'\n')
subprocess.run([sys.executable,str(R/'tools/project_work_items.py'),'--render'],cwd=R,check=True)
subprocess.run([sys.executable,str(R/'tools/project_work_items.py')],cwd=R,check=True)
print('Only owned Mameluke evidence appended; all status/approval fields retained')
