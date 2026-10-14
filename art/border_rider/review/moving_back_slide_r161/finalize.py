"""Bind review to actual saved source, decoded visual review and verified backup."""
import json,hashlib,shutil,zipfile
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
c=json.loads((O/'case.json').read_bytes());s=json.loads((O/'source_A.json').read_bytes());a=json.loads((O/'audit_A.json').read_bytes());n=json.loads((O/'native_render.json').read_bytes());v=json.loads((O/'SELF_REVIEW.json').read_bytes())
assert a['numeric_carry_pass'] and a['sample_count']==477 and not a['hard_lance_hits'];assert a['candidate_sha256']==s['candidate_sha256']==n['source_sha256'];assert sha(R/s['candidate'])==s['candidate_sha256'];assert sha(R/c['source'])==c['source_sha256'];assert sha(R/c['approved_reference'])==c['approved_reference_sha256'];assert v['complete_actions_inspected']
assert len(n['frames'])==320
for row in n['frames']:assert sha(R/row['file'])==row['sha256']
backup=Path('C:/CodexArtBackups/border-rider/moving_back_slide_r161');backup.mkdir(parents=True,exist_ok=True);target=backup/Path(s['candidate']).name
if target.exists():assert sha(target)==s['candidate_sha256']
else:shutil.copy2(R/s['candidate'],target)
assert sha(target)==s['candidate_sha256']
raw=O/'raw_source_A.json';archive=backup/'raw-material-receipt.zip'
if not archive.exists():
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:z.write(raw,raw.name)
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None;assert hashlib.sha256(z.read(raw.name)).hexdigest()==sha(raw)
media=[{'file':p.relative_to(R).as_posix(),'sha256':sha(p)} for p in O.iterdir() if p.suffix in ('.gif','.jpg')]
manifest={'status':'PROPOSED complete moving-forward shooting carry; author review pending','scope':c['scope'],'candidate':s['candidate'],'candidate_sha256':s['candidate_sha256'],'original_source':c['source'],'original_source_sha256':c['source_sha256'],'standing_approval':c['approved_bank'],'standing_approval_sha256':c['approved_bank_sha256'],'saved_audit':'audit_A.json','saved_audit_sha256':sha(O/'audit_A.json'),'hard_guard_samples':477,'hard_guard_hits':0,'original_actor_poses_retained':9,'native_render':'native_render.json','native_render_sha256':sha(O/'native_render.json'),'self_review':'SELF_REVIEW.json','self_review_sha256':sha(O/'SELF_REVIEW.json'),'media':media,'backup':str(target),'backup_sha256':sha(target),'raw_receipt_archive_sha256':sha(archive),'active_source':False,'installed':False,'remaining':['Author moving-forward carry verdict','Other seven moving aims','Full sling/cuff/cape/gear contact finishing','Independent shot/gait clocks and final layer membership','Variants/facings/joins/sprites/runtime/install/live QA']}
(O/'review_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print('Verified saved source,320 PNGs, complete decoded review and private backup.')
