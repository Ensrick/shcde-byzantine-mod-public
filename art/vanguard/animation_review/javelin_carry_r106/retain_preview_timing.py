"""Restore the original approved 60fps gait timing in every-two-frame GIFs."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
for kind in ('walk','sprint'):
 p=HERE/f'manifest_{kind}.json';m=json.loads(p.read_text());assert m['source_fps']==60;m['preview_fps']=30;p.write_text(json.dumps(m,indent=2)+'\n')
 for view in ('front_quarter','side','sword_side','rear_quarter'):
  p=HERE/f'{kind}_{view}_receipt.json';r=json.loads(p.read_text());assert r['sha256']==m['sha256'];r['preview_fps']=30;r['timing']='Every two source frames at 60fps: 30fps GIF, matching approved R101/R102 review timing.';p.write_text(json.dumps(r,indent=2)+'\n')
