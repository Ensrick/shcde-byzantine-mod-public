"""Combine completed camera batches without recomputing or retouching frames."""
import json,hashlib,shutil
from pathlib import Path
root=Path('C:/CodexArtBackups/lord-varangian/compact_walk_r23');out=root/'review_combined_v1'
folders={'front':root/'review_v1/front','quarter':root/'review_v1/quarter','side':root/'view_side_v1'}
assert all(len(list(p.glob('frame_*.png')))==60 for p in folders.values()),'Camera batch incomplete'
out.mkdir(exist_ok=False)
shutil.copy2(root/'review_v1/audit.json',out/'audit.json')
rows={}
for view,folder in folders.items():
 dest=out/view;dest.mkdir();rows[view]={}
 for p in sorted(folder.glob('frame_*.png')):
  shutil.copy2(p,dest/p.name);h=hashlib.sha256(p.read_bytes()).hexdigest();assert hashlib.sha256((dest/p.name).read_bytes()).hexdigest()==h;rows[view][p.name]=h
(out/'camera_batches.json').write_text(json.dumps(dict(candidate_sha256=json.loads((out/'audit.json').read_text())['candidate_sha256'],source_folders={v:str(p) for v,p in folders.items()},frame_hashes=rows,scope='Original audit and completed camera pixels copied exactly. Independent side batch replaces redundant side rendering in the combined job.'),indent=2))
print('Complete three-camera batches consolidated',out)
