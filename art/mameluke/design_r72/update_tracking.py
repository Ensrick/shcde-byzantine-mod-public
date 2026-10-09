"""Append only owned Mameluke art evidence; preserve every board status."""
from pathlib import Path
import sys,json,copy,subprocess
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');commit=sys.argv[1]
S=json.loads((H/'scene_receipt.json').read_text());C=json.loads((H/'equipped_saved_checks.json').read_text());P=json.loads((H/'preservation_checks.json').read_text());K=json.loads((H/'kit_fit_checks.json').read_text())
assert C['scene_sha256']==P['scene_sha256']==K['scene_sha256']==S['sha256'] and not C['failed_samples'] and not K['failed_samples']
assert (H/'archive_receipt.json').exists() and (H/'visual_review.json').exists()
append=f' Author2026-10-09 approves shown R71 horse-arrow saber/shield death: Excellent! Next. Exact47c5089f scene/GIF approval in owning design_r71/AUTHOR_APPROVAL_2026-10-09.json; historical proposal receipts retained. R72 ordinary plain-lance/Seljuk-shield death is READY FOR AUTHOR NATIVE REVIEW at private commit {commit}: same approved R70 body/horse/cloth/blood and shield drop, current32-vertex corrected sleeve and original trim-matched stowed saber. Separate native lance release8 with quarter-key palm attachment1..7; original fists/native guard limits unchanged. {C["samples"]} actual saved half-phase equipment/floor/guard/hold samples, {P["phases_per_scene"]} source/candidate native action geometry phases and exact original raw assets/rest/material/action preservation; {K["samples_per_scene"]} paired hip-kit rigidity/floor/new-contact phases, plus465 actual licensed render-only bow checks. Bounded whole scabbard support3degrees/29.944mm plus measured50mm planar path45..73, preserving the intact assembly; glove-only slide rejected for bow-case contact. No shape/material/body changes. Retained real late-release contact, omitted native stow-filter, pure-Z bound rejection and28.730um integer attachment drift, with original gates unchanged. Full97 native fall phases per3 views and1-second corpse hold, verified Downloads Mameluke_R72_Ordinary_Lance_Death_Review.zip in design_r72. Ordinary lance author verdict, lance-arrow counterpart, other variants/remaining actions/export/runtime/install/live acceptance remain open; no game or desktop.'
p=R/'PROJECT_WORK_ITEMS.json';raw=p.read_text(encoding='utf-8');before=json.loads(raw)
def row(x):
 if isinstance(x,dict):
  if x.get('id')=='X-MAMELUKE-01':return x
  for v in x.values():
   found=row(v)
   if found is not None:return found
 if isinstance(x,list):
  for v in x:
   found=row(v)
   if found is not None:return found
 return None
owned=row(before);assert owned is not None and append not in owned['evidence']
start=raw.index('"id": "X-MAMELUKE-01"');field=raw.index('"evidence": ',start)+len('"evidence": ')
old,length=json.JSONDecoder().raw_decode(raw[field:]);assert old==owned['evidence']
new=raw[:field]+json.dumps(old+append,ensure_ascii=False)+raw[field+length:];after=json.loads(new);expected=copy.deepcopy(before);row(expected)['evidence']+=append
assert after==expected and p.read_text(encoding='utf-8')==raw,'Concurrent board change; refuse overwrite'
p.write_text(new,encoding='utf-8')
with (R/'WORK_LOG.md').open('a',encoding='utf-8') as f:f.write('\n2026-10-09 Sol Mameluke R72 RESULT: '+append.strip()+'\n')
subprocess.run([sys.executable,str(R/'tools/project_work_items.py'),'--render'],cwd=R,check=True)
subprocess.run([sys.executable,str(R/'tools/project_work_items.py')],cwd=R,check=True)
print('Owned Mameluke evidence appended; all board statuses retained')
