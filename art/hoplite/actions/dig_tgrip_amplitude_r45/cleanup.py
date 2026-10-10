"""Remove only this revision's verified, encoded untracked composition scratch."""
import json,hashlib,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[3];OUT=H/'out'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
v=json.loads((OUT/'video_receipt.json').read_bytes());assert v['passed'] and sha(OUT/'motion_4view.mp4')==v['sha256'];folder=(OUT/'video_frames').resolve();assert folder.is_relative_to(OUT.resolve());removed=[]
for r in v['inputs']:
 p=(ROOT/r['path']).resolve();assert p.is_relative_to(folder) and sha(p)==r['sha256']
 assert subprocess.run(['git','ls-files','--error-unmatch','--',r['path']],cwd=ROOT,capture_output=True).returncode!=0
 removed.append(r);p.unlink()
receipt={'scope':'Only verified encoded native montage composition scratch. All original review renders, old scenes and current native scene preserved.','removed':removed,'reclaimed_bytes':sum(r['bytes'] for r in removed)};(H/'cleanup_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8');print('RECLAIMED',receipt['reclaimed_bytes'])
