from pathlib import Path
import json,hashlib,copy,subprocess,sys
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');C=json.loads((H/'case.json').read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(C['scene'])==C['scene_sha256']
for row in C['media']:assert sha(row['file'])==row['sha256']
record={'author_quote':"Great! What's next?",'date':'2026-10-09','source_commit':'c075231d53e4c5d083031210b1d104f47bc4adcb','scope':'Shown R76 coordinated full-speed plain-lance gallop, current representative native appearance only. No other action, variant, sprite/runtime or in-game acceptance inferred. R75 rejection remains historical; R74 relaxed approvals unchanged.','scene':C['scene'],'scene_sha256':C['scene_sha256'],'media':C['media'],'author_native_approval':True,'installed':False}
p=H/'AUTHOR_APPROVAL_2026-10-09.json';assert not p.exists();p.write_text(json.dumps(record,indent=2),encoding='utf-8')
tail="\n\nR76 shown coordinated full-speed lance gallop AUTHOR NATIVE APPROVED2026-10-09: \"Great! What's next?\" Exact scene/GIF hashes and source commit in design_r76/AUTHOR_APPROVAL_2026-10-09.json. Historical pending receipts remain unchanged; R75 rejected rider remains retained. Next native review: attentive/alert mounted idle, starting with lance loadout then saber. Cheer, remaining appearance/loadout banks, export/runtime/game delivery still open.\n"
for p in [H.parent/'TRACKER.md',H.parent/'CODEX_HANDOFF_2026-10-07.md']:
 with p.open('a',encoding='utf-8') as f:f.write(tail)
append=' Author2026-10-09 approves shown R76 coordinated full-speed lance gallop: Great! What\'s next? Exact native scene/GIF hashes and source commit c075231d recorded in owning design_r76/AUTHOR_APPROVAL_2026-10-09.json. R74 relaxed approvals preserved and historical R75 stiff-rider rejection retained. Next attentive/alert mounted lance and saber idle review; cheer, remaining appearances/loadouts/banks/export/runtime/install/game acceptance remain open. No new animation, sprites, runtime or game changes in this approval record.'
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
p=R/'PROJECT_WORK_ITEMS.json';raw=p.read_text(encoding='utf-8');before=json.loads(raw);owned=find(before);assert owned;start=raw.index('"id": "X-MAMELUKE-01"');field=raw.index('"evidence": ',start)+len('"evidence": ');old,length=json.JSONDecoder().raw_decode(raw[field:]);assert old==owned['evidence'];new=raw[:field]+json.dumps(old+append,ensure_ascii=False)+raw[field+length:];expected=copy.deepcopy(before);find(expected)['evidence']+=append;assert json.loads(new)==expected;assert p.read_text(encoding='utf-8')==raw,'Concurrent change; refuse overwrite';p.write_text(new,encoding='utf-8')
with (R/'WORK_LOG.md').open('a',encoding='utf-8') as f:f.write('\n2026-10-09 Sol Mameluke R76 AUTHOR APPROVAL: '+append.strip()+'\n')
subprocess.run([sys.executable,str(R/'tools/project_work_items.py'),'--render'],cwd=R,check=True);subprocess.run([sys.executable,str(R/'tools/project_work_items.py')],cwd=R,check=True)
print('Exact shown native R76 approval recorded; remaining scope stays open')
