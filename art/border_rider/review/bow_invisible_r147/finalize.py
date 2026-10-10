import json,hashlib,datetime,subprocess
from pathlib import Path
import visibility as v
O=Path(__file__).resolve().parent;R=O.parents[3]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(path,data):path.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8',newline='\n')
old=R/'art/border_rider/review/shoulder_sling_r146/review_manifest.json'
old_blob=subprocess.check_output(['git','show','45d5d5b4fe:art/border_rider/review/shoulder_sling_r146/review_manifest.json'],cwd=R)
assert old.read_bytes()==old_blob
dump(O/'AUTHOR_REJECTION.json',{'date':'2026-10-10','author_report':"That's the dumbest thing I've ever seen. Make it invisible when the bow is out.",
 'rejected':'R146F shoulder sling','source_commit':'45d5d5b4fe','review_manifest_sha256':sha(old),
 'media_and_scenes_preserved':True,'installed':False,'superseding_requirement':'Carried lance and its supports invisible in every bow state; retain spear-state lance.'})
bank=json.loads((O/'inputs.json').read_bytes());audit=json.loads((O/'audit.json').read_bytes())
assert len(bank['actions'])==29 and len(audit['actions'])==19
authority=R/'art/border_rider/review/equipment_idle_r136/inputs.json'
loadouts=json.loads(authority.read_bytes())
expected={'standing_aim_0' if r['id']=='standing_shot' else r['id'] for r in loadouts if not r['stowed']}
assert expected==v.BOW_ACTIONS,'Bow-state classification differs from equipped source authority'
for row in bank['actions']:
 assert sha(R/row['candidate'])==row['candidate_sha256'],row['id']
for row in audit['actions']:
 assert row['baseline_visible_samples'] and row['saved_half_frame_checks']>0
 assert sha(R/row['source'])==row['source_sha256']
views=json.loads((O/'render_manifest.json').read_bytes())
for row in views['frames']:
 expected=next(r for r in bank['actions'] if r['id']==row['action'])
 assert row['candidate_sha256']==expected['candidate_sha256'] and sha(O/row['file'])==row['sha256']
media=json.loads((O/'layout_manifest.json').read_bytes())
for row in media:assert sha(O/row['file'])==row['sha256']
logs=[]
for name in ('br_r147_hide_bow','br_r147_bow_proof'):
 for suffix in ('.log','.err'):
  src=R/'art/varangian/_scratch/logs'/(name+suffix);raw=src.read_bytes()
  tail='\n'.join(raw.decode('utf-8',errors='replace').splitlines()[-60:])
  tail=tail.replace(str(R),'<repo>').replace(str(R).replace('\\','/'),'<repo>').replace('C:\\Users\\danjo','<user>').replace('C:/Users/danjo','<user>')
  dest=O/(name+suffix+'.txt');dest.write_text(tail+'\n',encoding='utf-8',newline='\n')
  logs.append({'raw_sha256':hashlib.sha256(raw).hexdigest(),'sanitized':dest.name,'sha256':sha(dest)})
manifest={'schema':'r147-bow-invisible-review/1','date':'2026-10-10','state':'PROPOSED - source visibility correction reviewed offline; author verdict pending',
 'bow_actions_corrected':19,'other_actions_preserved':10,'saved_half_frame_checks':sum(r['saved_half_frame_checks'] for r in audit['actions']),
 'real_layer_adapter_samples':sum(r['export_layer_adapter_samples'] for r in audit['actions']),
 'inputs_sha256':sha(O/'inputs.json'),'audit_sha256':sha(O/'audit.json'),'media':media,'logs':logs,
 'equipment_state_authority':authority.relative_to(R).as_posix(),'equipment_state_authority_sha256':sha(authority),
 'self_review':'Native front, side and rear-quarter proofs inspected for forward stationary and rear riding shots; lance and support absent, bow/rider/horse/shield present. Visibility-only change, original motion preserved.',
 'author_source_review':'pending','sprites_exported':False,'installed':False,'live_acceptance':'pending',
 'remaining':'Full accepted coat/shield/facing sprite bank, layer/compositor/native assignment, installation and author live QA.'}
manifest['recipes_and_evidence_sha256']={p.name:sha(p) for p in O.iterdir() if p.is_file() and p.suffix in ('.py','.json','.md','.txt') and p.name!='review_manifest.json'}
dump(O/'review_manifest.json',manifest)
print('R147:19 bow sources hidden;',manifest['saved_half_frame_checks'],'saved half poses;10 other sources preserved; no export/install.')
