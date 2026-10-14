"""Preserve failed read-only helper before narrow Blender scene-range API correction."""
import json,shutil,hashlib,datetime
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[3];O=R/'art/varangian/review/axe_overhead_r1';D=O/'failures/inventory_a';D.mkdir(parents=True)
paths=[H/'inventory.py']+[O/n for n in ['inventory.log','inventory.err','inventory_worker.json']]
for p in paths:shutil.copy2(p,D/p.name)
(D/'FAILURE_RECEIPT.json').write_text(json.dumps({'collected_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'state':'READ_ONLY_INVENTORY_FAILED','cause':'Scene frame_range is not a Blender API property; use frame_start/frame_end. No scene saved or approved source modified.','files':{p.relative_to(R).as_posix():hashlib.file_digest(p.open('rb'),'sha256').hexdigest() for p in paths}},indent=2)+'\n')
s=(H/'inventory.py').read_text();assert s.count('list(sc.frame_range)')==1;(H/'inventory_b.py').write_text(s.replace('list(sc.frame_range)','[sc.frame_start,sc.frame_end]'))
