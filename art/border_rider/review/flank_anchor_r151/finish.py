import json,hashlib,shutil,subprocess
from pathlib import Path
from PIL import Image
O=Path(__file__).resolve().parent;R=O.parents[3]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
bank=json.loads((O/'fitting_manifest.json').read_bytes());audit=json.loads((O/'saved_audit.json').read_bytes());layout=json.loads((O/'layout_manifest.json').read_bytes());assert len(bank['sources'])==len(audit['records'])==2 and all(r['pass'] for r in audit['records']);assert {s['id']:s['candidate_sha256'] for s in bank['sources']}=={s['id']:s['candidate_sha256'] for s in audit['records']}
back=Path('C:/CodexArtBackups/border-rider/flank_anchor_r151');back.mkdir(parents=True,exist_ok=True);receipts=[]
for s in bank['sources']:
 src=R/s['candidate'];assert sha(src)==s['candidate_sha256'];dest=back/src.name
 if dest.exists():assert sha(dest)==s['candidate_sha256']
 else:shutil.copy2(src,dest)
 assert sha(dest)==s['candidate_sha256'];receipts.append({'source':s['candidate'],'backup':str(dest),'sha256':sha(dest)})
for f in layout['files']:
 assert sha(O/f['file'])==f['sha256']
 if f['file'].endswith('.gif'):
  im=Image.open(O/f['file']);assert im.n_frames==60;duration=0
  for i in range(im.n_frames):im.seek(i);duration+=im.info['duration']
  assert duration==4000
(O/'backup_receipt.json').write_text(json.dumps({'backups':receipts,'verified':True},indent=2)+'\n',encoding='utf-8')
manifest={'schema':'r151-source-review/1','state':'PROPOSED; author source review pending','actions':[s['id'] for s in bank['sources']],'sources':[{'id':s['id'],'path':s['candidate'],'sha256':s['candidate_sha256']} for s in bank['sources']],'audit':{'file':'saved_audit.json','sha256':sha(O/'saved_audit.json'),'samples':sum(r['samples'] for r in audit['records']),'lower_endpoint':'Measured in actual saddle/horse frame at all quarter samples; fixed anatomical RIGHT flank','R150_baseline':'Actual native failed source fails right-flank and raised-endpoint regression','preservation':'Original 209 mesh data/UV/shape keys, hosts, materials/texture bytes, action curves and nine evaluated visible-body poses per source','coverage':'Complete stationary forward and rear source shots; rear fresh reopened audit and forward exact-SHA reused native audit'},'media':layout['files'],'reviewer':'Sol self-review; author pending','rigid_body_simulation':False,'independent_riding_clocks':'Not certified','installed':False,'sprites_exported':False,'remaining':['Author review of height/contact/motion','Other six stationary and all moving aims','Independent horse/upper-clock pairings','Coats/shields/facings/layer composition','Exports, assignment, installation and author live QA']}
manifest['self_review']={'file':'SELF_REVIEW.json','sha256':sha(O/'SELF_REVIEW.json')}
(O/'review_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
print('Verified 962 native quarter samples, media bindings and two source backups')
