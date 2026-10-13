from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent
S=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));M=json.loads((H/'media_receipt.json').read_text(encoding='utf-8'))
review=json.loads((H/'SELF_REVIEW.json').read_text(encoding='utf-8'));assert review['all_native_images_inspected'] and review['author_review']=='pending'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
native=Path(S['scene']);assert sha(native)==S['scene_sha256']
out=Path(M['output']);dest=out.parent/'Mameluke_R100_Cuff_Review.zip';assert not dest.exists()
files=[(native,'native/'+native.name)]
files.extend((p,'review/'+p.name) for p in out.iterdir() if p.is_file())
files.extend((p,'recipe/'+p.relative_to(H).as_posix()) for p in H.rglob('*') if '_work' not in p.relative_to(H).parts and p.suffix in ['.py','.ps1','.json','.md'] and p.name!='backup_receipt.json')
manifest=[{'member':m,'sha256':sha(p),'bytes':p.stat().st_size} for p,m in files]
with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_STORED,allowZip64=True) as z:
 for p,m in files:z.write(p,m)
 z.writestr('MANIFEST.json',json.dumps(manifest,indent=2))
with zipfile.ZipFile(dest) as z:
 assert z.testzip() is None
 for r in manifest:
  with z.open(r['member']) as stream:assert hashlib.file_digest(stream,'sha256').hexdigest()==r['sha256']
(H/'backup_receipt.json').write_text(json.dumps({'archive':str(dest),'sha256':sha(dest),'bytes':dest.stat().st_size,'members':len(manifest),'crc_and_all_member_sha256_verified':True,'purpose':'Packed already-baked native, inspection gallery and recipes. Recipes require original private/shared source trees. Pending author review; not sprites/game delivery.'},indent=2),encoding='utf-8')
print('Native/gallery backup verified:',dest)
