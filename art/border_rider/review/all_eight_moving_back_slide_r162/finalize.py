"""Bind actual complete reviewed sources/pixels and verify private source backups."""
import json,hashlib,shutil,zipfile
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
inputs=json.loads((O/'inputs.json').read_bytes());native=json.loads((O/'native_bank.json').read_bytes());visual=json.loads((O/'SELF_REVIEW.json').read_bytes());assert visual['complete_actions_inspected'];assert len(native['bank'])==8
backup=Path('C:/CodexArtBackups/border-rider/all_eight_moving_back_slide_r162');backup.mkdir(parents=True,exist_ok=True);bank=[];raws=[]
for row in native['bank']:
    i=row['index'];assert sha(R/row['candidate'])==row['candidate_sha256'];assert sha(R/row['source'])==row['source_sha256'];assert sha(R/row['approved_reference'])==row['approved_reference_sha256'];assert len(row['frames'])==240
    for frame in row['frames']:assert sha(R/frame['file'])==frame['sha256']
    result={k:v for k,v in row.items() if k!='frames'}
    if i:
        audit=R/row['audit'];a=json.loads(audit.read_bytes());assert a['numeric_carry_pass'] and a['sample_count']==477 and not a['hard_lance_hits'];assert a['candidate_sha256']==row['candidate_sha256'];dest=backup/Path(row['candidate']).name
        if dest.exists():assert sha(dest)==row['candidate_sha256']
        else:shutil.copy2(R/row['candidate'],dest)
        assert sha(dest)==row['candidate_sha256'];result.update(audit=audit.relative_to(R).as_posix(),audit_sha256=sha(audit),quarter_samples=477,hard_hits=0,original_poses=9,backup=str(dest),backup_sha256=sha(dest))
    bank.append(result)
raws=list(O.glob('raw_source_*.json'));failed=[]
for p in raws:
    record=json.loads(p.read_bytes());source=R/record['candidate'];assert sha(source)==record['candidate_sha256'];dest=backup/source.name
    if not dest.exists():shutil.copy2(source,dest)
    assert sha(dest)==record['candidate_sha256']
for p in O.glob('audit_*.json'):
    a=json.loads(p.read_bytes())
    if not a['numeric_carry_pass']:failed.append({'audit':p.name,'sha256':sha(p),'candidate_sha256':a['candidate_sha256'],'hard_hit_count':len(a['hard_lance_hits']),'status':'FAILED; preserved, not selected'})
archive=backup/'raw-material-receipts.zip'
if not archive.exists():
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for p in raws:z.write(p,p.name)
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    for p in raws:assert hashlib.sha256(z.read(p.name)).hexdigest()==sha(p)
media=[{'file':p.relative_to(R).as_posix(),'sha256':sha(p)} for p in O.iterdir() if p.suffix in ('.gif','.jpg')]
manifest={'status':'PROPOSED complete all-eight moving carry comparison; seven new author verdicts pending','scope':inputs['scope'],'forward_approval':inputs['forward_approval'],'forward_approval_sha256':inputs['forward_approval_sha256'],'bank':bank,'failed_trials_preserved':failed,'native_bank':'native_bank.json','native_bank_sha256':sha(O/'native_bank.json'),'self_review':'SELF_REVIEW.json','self_review_sha256':sha(O/'SELF_REVIEW.json'),'media':media,'raw_receipt_archive_sha256':sha(archive),'active_source':False,'installed':False,'remaining':['Author verdicts on seven new moving carries and combined comparison','Full sling/cuff/cape/gear contact finishing','Independent upper-shot/horse clocks and final layer membership','Variants/facings/joins/sprite export/runtime/install/live QA']}
(O/'review_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print('Verified8 sources,1920 native PNGs,7 full saved guards and private backups.')
