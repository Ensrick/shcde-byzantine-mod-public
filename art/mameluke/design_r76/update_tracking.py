from pathlib import Path
import json,hashlib,copy,subprocess,sys
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');C=json.loads((H/'case.json').read_text(encoding='utf-8'));commit=sys.argv[1]
assert not C['author_native_approval'] and not C['installed'];assert hashlib.sha256(Path(C['scene']).read_bytes()).hexdigest()==C['scene_sha256']
d=C['head_motion'];append=f' Author2026-10-09 rejects shown R75 native gallop: rider extremely stiff, head rocks with horse. Exact quote/scene/GIF hashes in owning design_r76/intake.json; R75 failed native review remains retained, no install. R76 READY FOR AUTHOR NATIVE REVIEW at private commit {commit}, design_r76/case.json: coordinated lower-back/chest/neck additive counter-pitch on same original complete stride, head pitch range {d["source_head_pitch_range_deg"]:.2f} to {d["candidate_head_pitch_range_deg"]:.2f} degrees, AP head travel {d["source_head_AP_range_m"]:.3f} to {d["candidate_head_AP_range_m"]:.3f}m. Original seated hips/legs/40 fingers, rigid palm/lance mount, arm guards, meshes/shaders/source actions preserved at65 actual saved half phases. Full32 native phases in3 views and same-camera original/candidate GIF. Exact bind-length audit recovery and source negative evidence in INCIDENT.md. Original horse/barding/tack motion and known rear wrap seam retained. R74 relaxed idle approval unchanged. Native verdict pending, other appearances/actions/sprites/runtime/install/game remain open. Verified Downloads Mameluke_R76_Riding_Balance_Review.zip; no game/Steam/desktop.'
def row(x):
 if isinstance(x,dict):
  if x.get('id')=='X-MAMELUKE-01':return x
  for v in x.values():
   r=row(v)
   if r is not None:return r
 elif isinstance(x,list):
  for v in x:
   r=row(v)
   if r is not None:return r
 return None
p=R/'PROJECT_WORK_ITEMS.json';raw=p.read_text(encoding='utf-8');before=json.loads(raw);owned=row(before);assert owned and append not in owned['evidence'];start=raw.index('"id": "X-MAMELUKE-01"');field=raw.index('"evidence": ',start)+len('"evidence": ');old,length=json.JSONDecoder().raw_decode(raw[field:]);assert old==owned['evidence'];new=raw[:field]+json.dumps(old+append,ensure_ascii=False)+raw[field+length:];expected=copy.deepcopy(before);row(expected)['evidence']+=append;assert json.loads(new)==expected;assert p.read_text(encoding='utf-8')==raw,'Concurrent update; refuse overwrite';p.write_text(new,encoding='utf-8')
with (R/'WORK_LOG.md').open('a',encoding='utf-8') as f:f.write('\n2026-10-09 Sol RESULT R76 Mameluke: '+append.strip()+'\n')
subprocess.run([sys.executable,str(R/'tools/project_work_items.py'),'--render'],cwd=R,check=True);subprocess.run([sys.executable,str(R/'tools/project_work_items.py')],cwd=R,check=True);print('Owned Mameluke evidence updated; all shared statuses preserved')
