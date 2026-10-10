"""Freeze final quality-trial rejection; clearing one phase never fixes a fall."""
from pathlib import Path
import json,hashlib
here=Path(__file__).parent;folder=Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14/collision_quality_v1')
failure=json.loads((folder/'rejection.json').read_text())
assert failure['frame']==140 and failure['crossings']=={'Lord_Helmet_Cylinder.001':82}
assert not (folder/'Lord_Death_Unified_R14.blend').exists()
rows=json.loads((folder/'native_shell_checkpoints.json').read_text());assert not next(r for r in rows if r['frame']==130)['contacts']
files=[p for p in folder.iterdir() if p.is_file() and p.suffix in ['.json','.npz','.blend','.py']]
logs=here.parents[3]/'art/varangian/_scratch/logs'
record=dict(state='REJECTED',failure=failure,authorApproved=False,fullCandidateSaved=False,
 artifacts={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
 native_logs={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [logs/'lord_death_r14_collision_quality_v1.log',logs/'lord_death_r14_collision_quality_v1.err']},
 collector_error=dict(script='record_contact_phase_regression_v1.py',sha256=hashlib.sha256((here/'record_contact_phase_regression_v1.py').read_bytes()).hexdigest(),error="KeyError: crossings; actual native-shell receipt uses contacts. No phase receipt was written."),
 finding='Collision iterations12->48 clear earlier frame130 but still fail frame140. No complete action or correction established.',
 next_investigation='Fully pinned collar-face safety and exact original attachment following, preserving original source body and all target trajectories.',
 scope='Private failed cloak only; no sprites/export/install or author review proposal.')
(here/'REJECTED_CONTACT_QUALITY_V1.json').write_text(json.dumps(record,indent=2)+'\n')
print('Rejected quality test140 preserved; first-phase improvement is not completion.')
