"""Repair only the source-hardware authority reference, preserve failed helper."""
import json,shutil,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[3];O=R/'art/varangian/review/axe_overhead_r1';F=O/'failures/check_g_authority';F.mkdir(parents=True,exist_ok=False)
for p in [H/'check_g.py']+[O/n for n in ['check_g.log','check_g.err','check_g_worker.json']]:shutil.copy2(p,F/p.name)
(F/'FAILURE_RECEIPT.json').write_text(json.dumps({'cause':'Candidate suffix substitution also renamed the immutable source-hardware manifest path. Checker stopped before native candidate checks; scene unchanged.','files':{p.name:hashlib.file_digest(p.open('rb'),'sha256').hexdigest() for p in F.iterdir() if p.is_file()}},indent=2)+'\n');s=(H/'check_g.py').read_text().replace('left_arm_connection_r1/manifest_g.json','left_arm_connection_r1/manifest_e.json');(H/'check_h.py').write_text(s)
