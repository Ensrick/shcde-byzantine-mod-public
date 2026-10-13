"""One verified portable native-review backup, after complete media/self-review."""
from pathlib import Path
import json,hashlib,zipfile
H=Path(__file__).resolve().parent
def sha(path):
 with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
media=json.loads((H/'media_receipt.json').read_text())
review=json.loads((H/'SELF_REVIEW.json').read_text())
assert review['native_review_complete'] and review['author_review']=='pending'
root=Path(media['output'])
dest=root.parent/'Mameluke_R99_Scale_Attentive_Review.zip'
assert not dest.exists()
inputs=[]
for kind in ['idle']:
 receipt=json.loads((H/(kind+'_scene_receipt.json')).read_text())
 path=Path(receipt['scene']);assert sha(path)==receipt['scene_sha256']
 inputs.append((path,'native/'+path.name))
for path in sorted(root.iterdir()):
 if path.is_file():inputs.append((path,'review/'+path.name))
for path in sorted(H.rglob('*')):
 if '_work' in path.relative_to(H).parts:continue
 if path.is_file() and path.suffix in ['.py','.ps1','.json','.md'] and path.name!='backup_receipt.json':inputs.append((path,'recipe/'+path.relative_to(H).as_posix()))
manifest=[{'member':member,'sha256':sha(path),'bytes':path.stat().st_size,'source':str(path)} for path,member in inputs]
with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_STORED,allowZip64=True) as archive:
 for path,member in inputs:archive.write(path,member)
 archive.writestr('MANIFEST.json',json.dumps(manifest,indent=2))
with zipfile.ZipFile(dest) as archive:
 assert archive.testzip() is None
 for row in manifest:
  with archive.open(row['member']) as stream:
   assert hashlib.file_digest(stream,'sha256').hexdigest()==row['sha256'],row
receipt={'archive':str(dest),'sha256':sha(dest),'bytes':dest.stat().st_size,'members':manifest,'crc_and_all_member_sha256_verified':True,'purpose':'Portable already-baked native scenes and review gallery; recipe requires the original private/shared source trees and motion capture inputs. Detailed licensed render-only bow is excluded from native scenes. Not sprite/game delivery.','author_review':'pending','installed':False}
(H/'backup_receipt.json').write_text(json.dumps(receipt,indent=2))
print(json.dumps({k:v for k,v in receipt.items() if k!='members'},indent=2))
