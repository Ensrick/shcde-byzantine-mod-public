from pathlib import Path
import json,hashlib,copy,subprocess,sys
H=Path(__file__).resolve().parent;R=H.parents[2].parent/'shcde-byzantine-mod';S=json.loads((H/'scene_receipt.json').read_text());V=json.loads((H/'review_receipt.json').read_text());P=json.loads((H/'package_receipt.json').read_text())
assert V['self_review_complete'] and P['crc_and_all_entry_sha256_verified']
line='2026-10-10 Sol R82 Mameluke lance slow-walk BARDING NATIVE CANDIDATE: front/rear fitted native walking armor and sewn hems clear actual weighted horse legs at65 whole/half samples; shield checks pass, geometry loops close. Material-only restoration of original visible gold front edge preserves all4 garment surfaces exactly at65 reopened samples; contact-proof reuse disclosed. Original123 meshes,132 shaders,30 actions preserved; target horse/rider pose unchanged. Three-view complete32-phase40fps walking review, source comparison proof and verified Downloads ZIP in private shcde-mameluke-design/art/mameluke/design_r82. R81 walking motion author approved only; R82 garment visual approval PENDING, no export/install/game. R81 narrative front-pass claim corrected from its immutable actual failed receipt. Next saber slow walk, all appearance/team/horse/loadout eight-facing gallery and Mameluke mounted-bow independent layer/gait verification remain OPEN.'
for name in ['TRACKER.md','DESIGN.md','CODEX_HANDOFF_2026-10-07.md']:
 with (H.parent/name).open('a',encoding='utf-8') as f:f.write('\n'+line+'\n')
with (R/'WORK_LOG.md').open('a',encoding='utf-8') as f:f.write('\n'+line+' Native SHA256 '+S['scene_sha256']+'; local archive SHA256 '+P['sha256']+'. Sol self-review only. No desktop/game work.\n')
def find(x):
 if isinstance(x,dict):
  if x.get('id')=='X-MAMELUKE-01':return x
  for v in x.values():
   r=find(v)
   if r is not None:return r
 elif isinstance(x,list):
  for v in x:
   r=find(v)
   if r is not None:return r
 return None
p=R/'PROJECT_WORK_ITEMS.json';raw=p.read_bytes().decode('utf-8');before=json.loads(raw);row=find(before);assert row
start=raw.index('"id": "X-MAMELUKE-01"');pos=raw.index('"evidence": ',start)+len('"evidence": ');old,n=json.JSONDecoder().raw_decode(raw[pos:]);assert old==row['evidence'];new=raw[:pos]+json.dumps(old+' '+line,ensure_ascii=False)+raw[pos+n:];expected=copy.deepcopy(before);find(expected)['evidence']+=' '+line;assert json.loads(new)==expected;assert p.read_bytes().decode('utf-8')==raw,'Concurrent board edit; refuse overwrite';p.write_bytes(new.encode('utf-8'))
for args in [['--render'],[]]:subprocess.run([sys.executable,str(R/'tools/project_work_items.py')]+args,cwd=R,check=True)
print('## R82 source candidate tracked; author/game approval remains pending')
