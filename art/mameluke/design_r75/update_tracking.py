"""Fresh row-owned evidence append; shared state/statuses remain intact."""
from pathlib import Path
import json,hashlib,copy,sys,subprocess
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');commit=sys.argv[1];C=json.loads((H/'case.json').read_text());Z=json.loads((H/'archive_receipt.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();assert sha(C['scene'])==C['scene_sha256'] and sha(C['gif'])==C['gif_sha256']
assert not C['author_native_approval'] and not C['installed']
append=f' Author2026-10-09 approves shown R74 relaxed mounted saber/lance idles: Great I like it. Exact native scene/GIF approval stored in owning design_r74/AUTHOR_APPROVAL_2026-10-09.json. Requests lance pointing forward at full speed. R75 separate complete0.8s forward lance gallop READY FOR AUTHOR NATIVE REVIEW at private commit {commit}, owning design_r75/case.json: current approved appearance, original40 fingers/guard constraints and source meshes/materials/actions retained; guarded ready arm reused from complete R67 action, actual CC0-derived full32-phase Horse_Gallop matched to original R51j/R52 armor capture. Derived native horse/barding/tack source surfaces, live saddle underlap,65 saved/reopened pose/equipped/source-surface phases,33 detailed render-only bow phases and96 native PNG framing checks. Primary-only clock mistake retained and actual RED/GREEN source regression added; existing native rear cloth wrap seam retained. Verified Downloads {Path(Z["zip"]).name}. Native author verdict pending; alert idle/cheer/other appearances/variants/export/runtime/install/game acceptance remain open. No game/Steam/desktop.'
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
p=R/'PROJECT_WORK_ITEMS.json';raw=p.read_text(encoding='utf-8');before=json.loads(raw);owned=row(before);assert owned and append not in owned['evidence'];start=raw.index('"id": "X-MAMELUKE-01"');field=raw.index('"evidence": ',start)+len('"evidence": ');old,length=json.JSONDecoder().raw_decode(raw[field:]);assert old==owned['evidence'];new=raw[:field]+json.dumps(old+append,ensure_ascii=False)+raw[field+length:];expected=copy.deepcopy(before);row(expected)['evidence']+=append;assert json.loads(new)==expected;assert p.read_text(encoding='utf-8')==raw,'Concurrent row change; refuse overwrite';p.write_text(new,encoding='utf-8')
with (R/'WORK_LOG.md').open('a',encoding='utf-8') as f:f.write('\n2026-10-09 Sol Mameluke R75 RESULT: '+append.strip()+'\n')
subprocess.run([sys.executable,str(R/'tools/project_work_items.py'),'--render'],cwd=R,check=True);subprocess.run([sys.executable,str(R/'tools/project_work_items.py')],cwd=R,check=True);print('Only X-MAMELUKE-01 evidence appended; shared statuses preserved')
