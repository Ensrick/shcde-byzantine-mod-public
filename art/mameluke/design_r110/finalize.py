"""Freeze review authority and verify a private complete native/media backup."""
from pathlib import Path
import json,hashlib,zipfile,shutil
H=Path(__file__).resolve().parent;O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r110')
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
banks={s:json.loads((H/(s+'_scene_receipt.json')).read_text()) for s in ['scale','lamellar']};m=json.loads((H/'media_receipt.json').read_text());q=json.loads((H/'SELF_REVIEW.json').read_text());assert q['all_complete_loops_and_static_proofs_inspected']
for b in banks.values():assert sha(b['scene'])==b['scene_sha256']
for name,digest in m['files'].items():assert sha(Path(m['review']).parent/name)==digest
record={'review':m['review'],'native_banks':{s:{'scene':b['scene'],'sha256':b['scene_sha256'],'presets':list(b['presets'])} for s,b in banks.items()},'scope':'Four complete full-speed riding native clips, scale/lamellar and saber/lance; current original fitted hands/outfits, approved source gait and time.','author_review':'pending','installed':False,'next_after_author_approval':'Current-outfit combat, bow/death banks and full variants; see CURRENT_CHECKLIST.md.'}
(H/'CURRENT_REVIEW.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
paths={}
for b in banks.values():paths['native/'+Path(b['scene']).name]=Path(b['scene'])
for p in H.iterdir():
    if p.is_file() and p.suffix in ['.py','.md','.json','.ps1','.log','.err'] and p.name!='backup_receipt.json':paths['recipes/'+p.name]=p
for folder in ['review','frames','run_inputs']:
    for p in (O/folder).rglob('*'):
        if p.is_file():paths[folder+'/'+p.relative_to(O/folder).as_posix()]=p
for p in O.glob('*_source.npz'):paths['capture/'+p.name]=p
for p in O.glob('lamellar_cuff_*.png'):paths['matched_baseline/'+p.name]=p
estimate=sum(p.stat().st_size for p in paths.values());free=shutil.disk_usage(O).free;assert free>estimate*2+1024**3
archive=O/'Mameluke_R110_Full_Speed_Riding_Review_Backup.zip';assert not archive.exists()
manifest={name:{'bytes':p.stat().st_size,'sha256':sha(p)} for name,p in paths.items()}
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3,allowZip64=True) as z:
    for name,p in paths.items():z.write(p,name)
    z.writestr('MANIFEST.json',json.dumps(manifest,indent=2))
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    for name,v in manifest.items():
        h=hashlib.sha256()
        with z.open(name) as f:
            for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
        assert h.hexdigest()==v['sha256'],name
(H/'backup_receipt.json').write_text(json.dumps({'archive':str(archive),'archive_sha256':sha(archive),'bytes':archive.stat().st_size,'input_bytes':estimate,'disk_free_before':free,'members':len(manifest)+1,'CRC_and_all_member_sha256_verified':True,'author_review':'pending','installed':False},indent=2)+'\n',encoding='utf-8')
print('Native/media backup verified:',archive)
