"""Freeze a reviewable native bank; verify archive CRC and every member SHA."""
from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent;P=H.parents[2]
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r108')
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
banks=json.loads((H/'banks_receipt.json').read_text());media=json.loads((H/'media_receipt.json').read_text());review=Path(media['review']).parent
for b in banks.values():assert sha(b['scene'])==b['scene_sha256']
for name,digest in media['files'].items():assert sha(review/name)==digest
self_review=json.loads((H/'SELF_REVIEW.json').read_text());assert self_review['all_complete_loops_and_static_proofs_inspected'] and self_review['author_review']=='pending'
current={'review':media['review'],'native_banks':{k:{'scene':v['scene'],'sha256':v['scene_sha256'],'presets':list(v['presets'])} for k,v in banks.items()},'scope':'Seven complete current-outfit idles: scale saber relaxed/attentive/look-around and scale/lamellar lance relaxed/attentive. Source motion and fingers preserved; native parent mounts for upright lance and hip saber.','author_review':'pending','installed':False,'next_after_author_approval':'Slow riding, then full-speed riding; do not start before author review.'}
(H/'CURRENT_REVIEW.json').write_text(json.dumps(current,indent=2)+'\n',encoding='utf-8')
paths={}
for style,b in banks.items():paths['native/'+Path(b['scene']).name]=Path(b['scene'])
for p in H.iterdir():
    if p.is_file() and p.suffix in ['.py','.md','.json','.ps1'] and p.name!='backup_receipt.json' and not p.name.endswith('_progress.json'):paths['recipes/'+p.name]=p
for p in review.iterdir():
    if p.is_file():paths['review/'+p.name]=p
for folder in ['proofs','loops_gpu','loops_gpu_lamellar','review_live','gpu_probe']:
    for p in (O/folder).rglob('*'):
        if p.is_file():paths[folder+'/'+p.relative_to(O/folder).as_posix()]=p
for p in O.glob('proof_check_*.jpg'):paths['static_inspection/'+p.name]=p
for p in O.glob('*.crash.txt'):paths['failure/'+p.name]=p
for p in (O/'unrecorded_frames').glob('*'):
    if p.is_file():paths['failure/unrecorded_frames/'+p.name]=p
for p in (O/'run_inputs').rglob('*'):
    if p.is_file():paths['run_inputs/'+p.relative_to(O/'run_inputs').as_posix()]=p
for p in H.iterdir():
    if p.suffix in ['.log','.err'] and p.is_file():paths['private_run_logs/'+p.name]=p
manifest={n:sha(p) for n,p in paths.items()};archive=O/'Mameluke_R108_Idle_Banks_Review_Backup.zip';assert not archive.exists()
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_STORED,allowZip64=True) as z:
    for name,p in paths.items():z.write(p,name)
    z.writestr('MANIFEST.json',json.dumps(manifest,indent=2))
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    for name,digest in manifest.items():
        with z.open(name) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==digest,name
(H/'backup_receipt.json').write_text(json.dumps({'archive':str(archive),'archive_sha256':sha(archive),'bytes':archive.stat().st_size,'members':len(manifest)+1,'all_member_CRC_and_SHA_verified':True,'native_banks':current['native_banks'],'review':media['review'],'author_review':'pending','installed':False},indent=2)+'\n',encoding='utf-8')
print('Verified native/review backup:',archive)
