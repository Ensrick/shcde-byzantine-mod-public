import json,hashlib,shutil
from pathlib import Path
from PIL import Image
O=Path(__file__).resolve().parent;R=O.parents[3];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
bank=json.loads((O/'fitting_manifest_clean.json').read_bytes());parts=[json.loads((O/('saved_audit_'+action+'_clean.json')).read_bytes())['records'][0] for action in ('standing_aim_0','standing_aim_4')]
assert {r['id']:r['candidate_sha256'] for r in bank['sources']}=={r['id']:r['candidate_sha256'] for r in parts}
audit={'schema':'r152-native-source-audit/2','records':parts,'author_review':'pending','installed':False,'coverage':'Two stationary sources only; original actor/texture/action preservation and 481 native quarter-frame equipment checks each. Garment contacts remain explicitly reported; not riding or independent clocks.'}
(O/'saved_audit_clean.json').write_text(json.dumps(audit,indent=2)+'\n')
layout=json.loads((O/'layout_manifest_clean.json').read_bytes());proof=json.loads((O/'proof_layout_clean.json').read_bytes());selfreview=json.loads((O/'SELF_REVIEW.json').read_bytes());assert selfreview['all_decoded_frames_reviewed'] is True
back=Path('C:/CodexArtBackups/border-rider/body_sling_r152');back.mkdir(parents=True,exist_ok=True);receipts=[]
for row in bank['sources']:
 src=R/row['candidate'];assert sha(src)==row['candidate_sha256'];dest=back/src.name
 if dest.exists():assert sha(dest)==row['candidate_sha256']
 else:shutil.copy2(src,dest)
 assert sha(dest)==row['candidate_sha256'];receipts.append({'source':row['candidate'],'backup':str(dest),'sha256':sha(dest)})
for row in layout['files']+proof['files']:
 assert sha(O/row['file'])==row['sha256']
 if row['file'].endswith('.gif'):
  im=Image.open(O/row['file']);assert im.n_frames==60;duration=0
  for i in range(60):im.seek(i);duration+=im.info['duration']
  assert duration==4000
(O/'backup_receipt.json').write_text(json.dumps({'verified':True,'backups':receipts},indent=2)+'\n')
manifest={'schema':'r152-body-sling-source-review/2','state':'PROPOSED preview only; garment clearance and author source review OPEN','actions':[r['id'] for r in bank['sources']],'sources':[{'id':r['id'],'path':r['candidate'],'sha256':r['candidate_sha256']} for r in bank['sources']],'audit':{'file':'saved_audit_clean.json','sha256':sha(O/'saved_audit_clean.json'),'samples':sum(r['samples'] for r in parts),'strict_clearance_pass':all(r['pass'] for r in parts),'coverage':audit['coverage']},'self_review':{'file':'SELF_REVIEW.json','sha256':sha(O/'SELF_REVIEW.json')},'prior_approval':{'file':'R151_LIMITED_APPROVAL.json','sha256':sha(O/'R151_LIMITED_APPROVAL.json')},'media':layout['files']+proof['files'],'physics_simulation':False,'installed':False,'sprites_exported':False,'remaining':['Clean up remaining garment contacts before promoting this fitting','Author source review of new upright carry and sling','Six other standing directions and all riding shots','Independent horse/upper clocks, variants/facings and layer composition','Final exports/assignment/install and author live QA']}
(O/'review_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print('Verified two source backups and exact media/audit bindings; no clearance acceptance or installation')
