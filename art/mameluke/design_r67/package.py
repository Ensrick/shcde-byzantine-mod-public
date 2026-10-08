"""Verify and package separate native candidates; author/game approval remains pending."""
from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent;BASE=Path('D:/CodexArt/shcde-mameluke-design')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
files={};actions=[]
for root in (H,H.parent/'design_r68'):
    for p in root.rglob('*'):
        if p.is_file() and '__pycache__' not in p.parts and p.name!='package_receipt.json':files['recipe/'+p.relative_to(H.parent).as_posix()]=p
for name,r in [('medium',H/'medium'),('downward',H/'downward'),('saber_upswing',H.parent/'design_r68')]:
    check=json.loads((r/'checks.json').read_text(encoding='utf-8'));assert not check['failed_samples']
    b=json.loads((r/'bake_receipt.json').read_text(encoding='utf-8'));assert b['save_reopen_verified']
    assert sha(Path(b['scene']))==b['sha256']
    v=json.loads((r/'visual_review.json').read_text(encoding='utf-8'));assert v['all_rendered_frames_inspected']
    media=json.loads((r/'media_receipt.json').read_text(encoding='utf-8'))
    files['native/'+Path(b['scene']).name]=Path(b['scene'])
    for item in media['media'].values():assert sha(Path(item['path']))==item['sha256'];files['media/'+name+'/'+Path(item['path']).name]=Path(item['path'])
    assert sha(Path(media['paired']))==media['paired_sha256'];files['media/'+name+'/two_angles.gif']=Path(media['paired'])
    actions.append(dict(action=name,native_scene_sha256=b['sha256'],author_review='pending',installed=False))
# Preserve the separately provisionally approved descending cut, verified against its actual authority.
a=json.loads((H.parent/'design_r65/AUTHOR_APPROVAL_2026-10-08.json').read_text(encoding='utf-8'))
for file,digest in a['files'].items():
    p=Path(file);assert sha(p)==digest
    if p.suffix=='.blend' or p.name=='sabre_single_downward_cut_full.gif':files['approved_downward_saber/'+p.name]=p
out=Path('C:/Users/danjo/Downloads/Mameluke_Attacks_R67_R68_Native_Review.zip')
inventory={n:sha(p) for n,p in files.items()}
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
    for name,p in files.items():z.write(p,name)
    z.writestr('SHA256_INVENTORY.json',json.dumps(inventory,indent=2))
with zipfile.ZipFile(out) as z:
    assert z.testzip() is None
    for n,digest in inventory.items():assert hashlib.sha256(z.read(n)).hexdigest()==digest,n
receipt=dict(backup=str(out),sha256=sha(out),bytes=out.stat().st_size,entries=len(inventory)+1,crc_verified=True,embedded_sha_verified=True,actions=actions,installed=False)
(H/'package_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');print(json.dumps(receipt,indent=2))
