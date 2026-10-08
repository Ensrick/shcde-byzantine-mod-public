"""Create and verify a local review backup from completed native artifacts."""
from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent;O=Path('D:/CodexArt/shcde-mameluke-design/design_r66')
checks=json.loads((H/'checks.json').read_text(encoding='utf-8'))
bake=json.loads((H/'bake_receipt.json').read_text(encoding='utf-8'))
media=json.loads((H/'media_receipt.json').read_text(encoding='utf-8'))
assert not checks['failed_samples'] and bake['save_reopen_verified']
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(Path(bake['scene']))==bake['sha256']
files={}
for p in H.iterdir():
    if p.is_file() and p.name!='package_receipt.json':files['recipe/'+p.name]=p
for name in ('Mameluke_R66_Medium_Lance_Thrust_Playable.blend','lance_two_angles_r66.gif','lance_right_r66.gif','lance_front_right_r66.gif','lance_arm_r66.gif','lance_review_timeline.jpg'):
    p=O/name;assert p.exists();files['review/'+name]=p
inventory={n:sha(p) for n,p in files.items()}
out=Path('C:/Users/danjo/Downloads/Mameluke_R66_Mounted_Lance_Thrust.zip')
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
    for name,p in files.items():z.write(p,name)
    z.writestr('SHA256_INVENTORY.json',json.dumps(inventory,indent=2))
with zipfile.ZipFile(out) as z:
    assert z.testzip() is None
    for n,h in inventory.items():assert hashlib.sha256(z.read(n)).hexdigest()==h,n
receipt=dict(backup=str(out),sha256=sha(out),bytes=out.stat().st_size,entries=len(inventory)+1,
    crc_verified=True,embedded_sha_inventory_verified=True,native_saved_reopened_verified=True,
    author_review='pending',installed=False)
(H/'package_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print(json.dumps(receipt,indent=2))
