"""Remove only superseded untracked R47 draft render pixels, keeping failure keys."""
import json,hashlib,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[3];OUT=(H/'out').resolve();removed=[]
assert (OUT/'failed_dirt_drop.blend').is_file() and (OUT/'key_4view_f00241.png').is_file()
for name in ('motion_review','motion_inbetweens'):
 folder=(OUT/name).resolve();assert folder.is_relative_to(OUT) and folder.name==name
 assert not subprocess.run(['git','ls-files','--',folder.relative_to(ROOT).as_posix()],cwd=ROOT,capture_output=True,check=True).stdout
 for p in folder.rglob('*.png'):
  p=p.resolve();assert p.is_relative_to(folder);removed.append({'path':p.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size});p.unlink()
(OUT/'draft_pixels_cleanup.json').write_text(json.dumps({'scope':'Only superseded R47 untracked draft full/sparse pixels. Exact failed scene, records, original render manifests and nine four-angle key boards/native key pixels preserved. Approved R46 and other owners untouched.','reclaimed_bytes':sum(r['bytes'] for r in removed),'removed':removed},indent=2)+'\n',encoding='utf-8');print('DRAFT_PIXELS_RECLAIMED',len(removed),sum(r['bytes'] for r in removed))
