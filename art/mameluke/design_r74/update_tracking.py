"""Append only owned evidence after private commit; preserve shared changes."""
from pathlib import Path
import copy,json,hashlib,subprocess,sys
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');commit=sys.argv[1]
C=json.loads((H/'case.json').read_text());A=json.loads((H/'archive_receipt.json').read_text());assert not C['author_native_approval'] and not C['installed']
for x in C['loadouts'].values():assert hashlib.sha256(Path(x['scene']).read_bytes()).hexdigest()==x['scene_sha256']
append=(f' Author2026-10-09 approves shown R73 lance-arrow death: Grand! Next? Exact scene/GIF approval in owning design_r73/AUTHOR_APPROVAL_2026-10-09.json. R74 relaxed mounted saber and lance idle loops READY FOR AUTHOR NATIVE REVIEW at private commit {commit}: complete3.6s loops, original40 finger bases/native guarded limbs/appearance/source actions preserved; native CC0 horse Idle and inherited local rider spine/head motion with horse-following seat, not human rider mocap. Corrected32-vertex lance sleeve retained and whole rigid pole mounted at original palm, fixing measured old.65 versus corrected1.333333m station mismatch without hand posing or relaxed gates. Dedicated derived saddle underlap follows actual horse surface. Each loadout289 actual saved/reopened pose/visible-patch comparisons,73 equipped native guard/contact/floor phases and73 actual licensed render-only bow phases pass. Complete72 native phases per3 views each,432 PNG edge checks and authoring phase-sheet/GIF-frame self-review. Verified Downloads Mameluke_R74_Relaxed_Mounted_Idles_Review.zip; exact native hashes and sampled-check limits in owning design_r74/case.json. Human verdict pending; remaining alert idle/movement/cheer/variants/export/runtime/install/game acceptance open. No game/Steam/desktop control.')
def row(x):
 if isinstance(x,dict):
  if x.get('id')=='X-MAMELUKE-01':return x
  for v in x.values():
   r=row(v)
   if r is not None:return r
 if isinstance(x,list):
  for v in x:
   r=row(v)
   if r is not None:return r
 return None
p=R/'PROJECT_WORK_ITEMS.json';raw=p.read_text(encoding='utf-8');before=json.loads(raw);owned=row(before);assert owned is not None and append not in owned['evidence']
start=raw.index('"id": "X-MAMELUKE-01"');field=raw.index('"evidence": ',start)+len('"evidence": ');old,length=json.JSONDecoder().raw_decode(raw[field:]);assert old==owned['evidence']
new=raw[:field]+json.dumps(old+append,ensure_ascii=False)+raw[field+length:];expected=copy.deepcopy(before);row(expected)['evidence']+=append;assert json.loads(new)==expected
assert p.read_text(encoding='utf-8')==raw,'Concurrent board change; refuse overwrite';p.write_text(new,encoding='utf-8')
with (R/'WORK_LOG.md').open('a',encoding='utf-8') as f:f.write('\n2026-10-09 Sol Mameluke R74 RESULT: '+append.strip()+'\n')
subprocess.run([sys.executable,str(R/'tools/project_work_items.py'),'--render'],cwd=R,check=True)
subprocess.run([sys.executable,str(R/'tools/project_work_items.py')],cwd=R,check=True)
print('Owned evidence appended; all shared statuses retained')
