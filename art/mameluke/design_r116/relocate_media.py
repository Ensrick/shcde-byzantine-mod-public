"""Move only this task's disposable generated images; never native/source data."""
from pathlib import Path
import json,hashlib,shutil
from PIL import Image
H=Path(__file__).parent;O=Path(json.loads((H/'TASK.json').read_text())['output']);R=Path('C:/CodexArtReviews/shcde-mameluke-r116');R.mkdir(parents=True,exist_ok=True);moved=[]
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert not (H/'media_relocation.json').exists()
for name in ['clock_frames','pilot','pilot2']:
 src=O/name
 if not src.exists():continue
 assert src.resolve().is_relative_to(O.resolve()) and not src.is_symlink()
 for p in src.rglob('*'):
  if not p.is_file():continue
  assert p.suffix.lower()=='.png' and not p.is_symlink(),p;digest=sha(p)
  try:
   with Image.open(p) as image:image.verify()
  except Exception as e:
   moved.append({'old':str(p),'sha256':digest,'discarded_incomplete_generated_png':True,'reason':str(e)});p.unlink();continue
  dest=R/p.relative_to(O);assert dest.resolve().is_relative_to(R.resolve());dest.parent.mkdir(parents=True,exist_ok=True);assert not dest.exists();shutil.move(str(p),str(dest));assert sha(dest)==digest;moved.append({'old':str(p),'path':str(dest),'sha256':digest})
(H/'media_relocation.json').write_text(json.dumps({'review':str(R),'files':moved,'scope':'Owned generated PNGs only; source scenes/textures/scripts/recipes stay outside disposable root. Invalid interrupted PNGs discarded after hash/error receipt.'},indent=2)+'\n');print('Moved verified disposable images:',len(moved))
