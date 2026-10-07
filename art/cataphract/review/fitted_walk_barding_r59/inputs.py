"""Restore verified frozen inputs from their recorded local archives, without altering sources."""
from pathlib import Path
import json,hashlib,shutil
H=Path(__file__).resolve().parent;W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/fitted_walk_barding_r59');W.mkdir(parents=True,exist_ok=True)
c=json.loads((H/'case.json').read_text(encoding='utf-8'));src=W.parent/'rigid_barding_r57'
for name in ['partition_walk.npz','probe_walk.npz','probe_walk.json','poll_fix.npz','targets_walk_rerun_check.npz']:
    p=src/name;expected=c['sources'].get(p.as_posix()) or c['sources'].get(str(p))
    assert expected and hashlib.sha256(p.read_bytes()).hexdigest()==expected,('changed/missing original input',p)
    shutil.copy2(p,W/('targets_walk.npz' if name=='targets_walk_rerun_check.npz' else name))
print('Verified R59 input archives restored; source files untouched.')
