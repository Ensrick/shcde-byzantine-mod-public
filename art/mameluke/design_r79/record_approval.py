from pathlib import Path
import json,hashlib,copy,subprocess,sys
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
C=json.loads((H/'case.json').read_text());M=json.loads((H/'media_receipt.json').read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(C['candidate_scene'])==C['candidate_scene_sha256']
for row in M['outputs']:assert sha(row['file'])==row['sha256']
record={'author_quote':'Good, next','date':'2026-10-10','source_commit':'af8bec1f4eacbefd24ca94a7a2304c813d825ed3','scope':'Shown R79 mounted saber cheer, representative ruddy armor/gold trim native appearance only. Lance, other palettes, sprites, runtime and game acceptance are not inferred. Existing approvals preserved.','scene':C['candidate_scene'],'scene_sha256':C['candidate_scene_sha256'],'media':M['outputs'],'author_native_approval':True,'installed':False}
p=H/'AUTHOR_APPROVAL_2026-10-10.json';assert not p.exists();p.write_text(json.dumps(record,indent=2),encoding='utf-8')
line='R79 mounted SABER cheer AUTHOR NATIVE APPROVED 2026-10-10: "Good, next". Exact native/GIF hashes and source commit af8bec1f4eac in design_r79/AUTHOR_APPROVAL_2026-10-10.json. Approval covers only the shown representative native saber cheer. Next R80 mounted lance cheer; other appearances/loadout banks, sprites/runtime/install/game remain open.'
for p in [H.parent/'TRACKER.md',H.parent/'CODEX_HANDOFF_2026-10-07.md',H.parent/'DESIGN.md']:
 with p.open('a',encoding='utf-8') as f:f.write('\n\n'+line+'\n')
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
p=R/'PROJECT_WORK_ITEMS.json';raw=p.read_text(encoding='utf-8');before=json.loads(raw);owned=find(before);assert owned
start=raw.index('"id": "X-MAMELUKE-01"');field=raw.index('"evidence": ',start)+len('"evidence": ');old,length=json.JSONDecoder().raw_decode(raw[field:]);assert old==owned['evidence']
new=raw[:field]+json.dumps(old+' '+line,ensure_ascii=False)+raw[field+length:];expected=copy.deepcopy(before);find(expected)['evidence']+=' '+line;assert json.loads(new)==expected;assert p.read_text(encoding='utf-8')==raw,'Concurrent change; refuse overwrite';p.write_text(new,encoding='utf-8')
with (R/'WORK_LOG.md').open('a',encoding='utf-8') as f:f.write('\n2026-10-10 Sol R79 approval / R80 CLAIM: '+line+' Private art/mameluke/design_r80 only: complete mounted lance cheer, exact R77 appearance/grip, full native review. Shared ownership limited to own log/evidence. No desktop, game, install or shared helper edits.\n')
for args in [['--render'],[]]:subprocess.run([sys.executable,str(R/'tools/project_work_items.py')]+args,cwd=R,check=True)
print('R79 exact native approval recorded; R80 lance cheer claimed.')
