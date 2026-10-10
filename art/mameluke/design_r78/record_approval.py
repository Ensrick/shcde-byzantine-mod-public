from pathlib import Path
import json,hashlib,copy,subprocess,sys
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
C=json.loads((H/'case.json').read_text(encoding='utf-8'));M=json.loads((H/'media_receipt.json').read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(C['candidate_scene'])==C['candidate_scene_sha256']
for row in M['outputs']:assert sha(row['file'])==row['sha256']
record={'author_quote':'Excellent! Next?','date':'2026-10-10','source_commit':'80566f5ba8dced595c87eb3b097d5b43b7633b07','scope':'Shown R78 attentive mounted saber idle, representative ruddy armor/gold trim native appearance only. Other palettes/loadouts, sprites/runtime and game acceptance are not inferred. R74 relaxed and R76 gallop approvals preserved.','scene':C['candidate_scene'],'scene_sha256':C['candidate_scene_sha256'],'media':M['outputs'],'author_native_approval':True,'installed':False}
p=H/'AUTHOR_APPROVAL_2026-10-10.json';assert not p.exists();p.write_text(json.dumps(record,indent=2),encoding='utf-8')
tail='\n\nR78 attentive mounted lance idle AUTHOR NATIVE APPROVED2026-10-10: "Excellent! Next?" Exact native/GIF hashes and source commit80566f5ba8 in design_r78/AUTHOR_APPROVAL_2026-10-10.json. Scope is the shown representative native saber idle. R74 relaxed/R76 gallop/R77 lance idle intact. Next R79 mounted saber cheer; cheer, remaining appearance/loadout banks, sprites/runtime/game delivery remain open.\n'
for p in [H.parent/'TRACKER.md',H.parent/'CODEX_HANDOFF_2026-10-07.md']:
 with p.open('a',encoding='utf-8') as f:f.write(tail)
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
new=raw[:field]+json.dumps(old+' '+tail.strip(),ensure_ascii=False)+raw[field+length:];expected=copy.deepcopy(before);find(expected)['evidence']+=' '+tail.strip();assert json.loads(new)==expected;assert p.read_text(encoding='utf-8')==raw,'Concurrent change; refuse overwrite';p.write_text(new,encoding='utf-8')
with (R/'WORK_LOG.md').open('a',encoding='utf-8') as f:f.write('\n2026-10-10 Sol Mameluke R78 AUTHOR APPROVAL: '+tail.strip()+'\n')
for args in [['--render'],[]]:subprocess.run([sys.executable,str(R/'tools/project_work_items.py')]+args,cwd=R,check=True)
print('R78 exact shown native approval recorded; R79 mounted saber cheer next.')
