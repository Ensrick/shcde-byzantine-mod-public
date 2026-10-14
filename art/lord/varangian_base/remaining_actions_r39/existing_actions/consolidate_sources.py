"""Finalize the valid split source capture without rewriting failed V1 evidence."""
from pathlib import Path
import json,hashlib
import numpy as np
ROOT=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39')
OWN=Path(__file__).resolve().parent
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
inventory_path=WORK/'inventory/INVENTORY.json';inventory=json.loads(inventory_path.read_text(encoding='utf-8-sig'))
assert inventory['source_sha256']=='33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04'
main=next(x for x in inventory['rigs'] if x['name']=='Shared_Humanoid_CC0_Rig');bones={b['name']:b for b in main['bones']}
v2=WORK/'existing_actions/samples_v2';receipt=json.loads((v2/'RECEIPT.json').read_text())
assert receipt['status']=='COMPLETE read-only exact-source capture' and len(receipt['sources'])==4
rows=[]
for folder,name in [('samples_v1','rest'),('samples_v2','overhead'),('samples_v2','sweep'),('samples_v2','right_diagonal'),('samples_v2','death')]:
 mpath=WORK/'existing_actions'/folder/(name+'.json');m=json.loads(mpath.read_text());p=Path(m['samples_file'])
 assert sha(m['source'])==m['sha256']==m['source_after_sha256'] and sha(p)==m['samples_sha256']
 a=next(o for o in m['animated_objects'] if o['name']==main['name'])
 changes=[]
 for n,b in m['rest'].items():
  if n not in bones:changes.append(dict(name=n,reason='missing current bone'));continue
  err=float(np.abs(np.array(b['matrix'])-bones[n]['matrix_local']).max())
  if err>2e-6 or b['parent']!=bones[n]['parent']:changes.append(dict(name=n,rest_error=err,source_parent=b['parent'],current_parent=bones[n]['parent']))
 assert not changes,(name,changes)
 with np.load(p) as data:
  phases=data['phases'];assert len(phases)==m['sample_count']
  assert len(phases)==int((m['range'][1]-m['range'][0])*2+1)
  assert np.array_equal(phases,np.arange(m['range'][0],m['range'][1]+.25,.5))
  for k in data.files:assert np.isfinite(data[k]).all(),(name,k)
 row=dict(name=name,source=m['source'],source_sha256=m['sha256'],metadata=str(mpath),metadata_sha256=sha(mpath),samples=str(p),samples_sha256=sha(p),sample_count=m['sample_count'],range=m['range'],fps=m['fps'],body_action=a['action'],body_action_slot=a['slot'],current_body_rest_hierarchy_mismatches=0,
  independent_animation_owners=[dict(object=o['name'],action=o['action'],slot=o['slot']) for o in m['animated_objects'] if o['action'] and o['name']!=main['name']],disabled_original_cloth=m['disabled_cloth'])
 rows.append(row)
result=dict(status='COMPLETE original approved action-source sampling; current-model arm adaptation pending',protected_model=dict(path=inventory['source'],sha256=inventory['source_sha256']),current_inventory=dict(path=str(inventory_path),sha256=sha(inventory_path)),actions=rows,
 sample_total=sum(r['sample_count'] for r in rows),native_launches=[dict(path=str(WORK/'existing_actions/PROCESS_V1.json'),sha256=sha(WORK/'existing_actions/PROCESS_V1.json'),status='PARTIAL rest valid; next source refused by memory gate; default Blender exit0 is not successful completion'),dict(path=str(WORK/'existing_actions/samples_v2_PROCESS.json'),sha256=sha(WORK/'existing_actions/samples_v2_PROCESS.json'),status='EXIT0 and complete four-source receipt')],
 coverage='Every half original frame across all five complete actions. Main body native basis/evaluated pose matrices, chest/world, two calibrated old palm matrices, actual mace world transform, source rest hierarchy and independent animation-owner curves captured. All five main-body rest/hierarchies match current R38. Five original source hashes unchanged. Source cloth explicitly disabled in read-only memory.',
 limits='Not a current-model action bank, visible donor-arm/mace grip fit, cloth solve, contact/visual/naturalness pass, production retiming, sprite export or game acceptance. Frozen original source metadata/receipts remain intact.')
(OWN/'SOURCES_RECEIPT.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print(json.dumps(dict(status=result['status'],total=result['sample_total'],actions=[dict(name=r['name'],count=r['sample_count'],action=r['body_action']) for r in rows]),indent=2))
