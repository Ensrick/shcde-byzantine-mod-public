"""Package only verified and visually inspected native timing candidates."""
from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
files={};actions=[]
for p in H.rglob('*'):
    if p.is_file() and '__pycache__' not in p.parts and p.name!='package_receipt.json':files['recipe/'+p.relative_to(H).as_posix()]=p
for stroke in ['downward','upward']:
    root=H/stroke;b=json.loads((root/'bake_receipt.json').read_text());c=json.loads((root/'checks.json').read_text());m=json.loads((root/'media_receipt.json').read_text());v=json.loads((root/'visual_review.json').read_text())
    assert b['save_reopen_verified'] and not c['failed_samples'] and v['all_rendered_frames_inspected']
    assert sha(b['scene'])==b['sha256'] and sha(m['paired'])==m['paired_sha256']
    files['native/'+Path(b['scene']).name]=Path(b['scene']);files['media/'+stroke+'/two_angles.gif']=Path(m['paired'])
    for name,r in m['media'].items():assert sha(r['path'])==r['sha256'];files['media/'+stroke+'/'+name+'.gif']=Path(r['path'])
    actions.append(dict(stroke=stroke,scene_sha256=b['sha256'],duration_seconds=b['period_seconds'],author_review='pending',installed=False))
case=json.loads((H/'case.json').read_text())
for r in case['sources']:assert sha(r['scene'])==r['sha256']
out=Path('C:/Users/danjo/Downloads/Mameluke_R69_Shorter_Saber_Attacks.zip');inventory={n:sha(p) for n,p in files.items()}
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
    for name,p in files.items():z.write(p,name)
    z.writestr('SHA256_INVENTORY.json',json.dumps(inventory,indent=2))
with zipfile.ZipFile(out) as z:
    assert z.testzip() is None
    for n,h in inventory.items():assert hashlib.sha256(z.read(n)).hexdigest()==h
result=dict(backup=str(out),sha256=sha(out),bytes=out.stat().st_size,entries=len(inventory)+1,crc_verified=True,embedded_sha_verified=True,actions=actions,installed=False)
(H/'package_receipt.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result,indent=2))
