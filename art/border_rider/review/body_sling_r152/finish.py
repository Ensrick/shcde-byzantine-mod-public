import json,hashlib,shutil,datetime
from pathlib import Path
from PIL import Image
O=Path(__file__).resolve().parent;R=O.parents[3];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
bank=json.loads((O/'fitting_manifest.json').read_bytes());audit=json.loads((O/'saved_audit.json').read_bytes());layout=json.loads((O/'layout_manifest.json').read_bytes());proof=json.loads((O/'proof_layout.json').read_bytes());selfreview=json.loads((O/'SELF_REVIEW.json').read_bytes());assert len(bank['sources'])==len(audit['records'])==2 and all(r['pass'] for r in audit['records']);assert {r['id']:r['candidate_sha256'] for r in bank['sources']}=={r['id']:r['candidate_sha256'] for r in audit['records']}
assert selfreview['author_review']=='pending' and selfreview['all_decoded_frames_reviewed'] is True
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
manifest={'schema':'r152-body-sling-source-review/1','state':'PROPOSED author source review pending','actions':[r['id'] for r in bank['sources']],'sources':[{'id':r['id'],'path':r['candidate'],'sha256':r['candidate_sha256']} for r in bank['sources']],'audit':{'file':'saved_audit.json','sha256':sha(O/'saved_audit.json'),'samples':sum(r['samples'] for r in audit['records']),'coverage':'Native reopened stationary forward/rear source shots, original actor preservation and sampled pole/sling attachment/clearance; not riding or independent clocks'},'self_review':{'file':'SELF_REVIEW.json','sha256':sha(O/'SELF_REVIEW.json')},'prior_approval':{'file':'R151_LIMITED_APPROVAL.json','sha256':sha(O/'R151_LIMITED_APPROVAL.json')},'media':layout['files']+proof['files'],'physics_simulation':False,'installed':False,'sprites_exported':False,'remaining':['Author source review of new upright carry and sling','Six other standing directions and all riding shots','Independent horse/upper clocks, variants/facings and layer composition','Final exports/assignment/install and author live QA']}
(O/'review_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print('Verified two source backups and exact final media/audit bindings')
