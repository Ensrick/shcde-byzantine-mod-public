"""Record only the reproduced first-failure phase, never full-action approval."""
from pathlib import Path
import hashlib,json
from datetime import datetime,timezone
here=Path(__file__).parent;root=Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14')
baseline=json.loads((root/'refined_spring_v1/rejection.json').read_text())
assert baseline['frame']==130 and baseline['crossings']=={'Lord_Helmet_Cylinder.001':22}
folder=root/'collision_quality_v1'
rows=json.loads((folder/'native_shell_checkpoints.json').read_text())
phase=next(row for row in rows if row['frame']==130)
assert not phase['crossings']
record=dict(recorded_at_utc=datetime.now(timezone.utc).isoformat(),state='PARTIAL_REGRESSION_ONLY',frame=130,
 baseline_actual2mm_shell=baseline,candidate_actual2mm_shell=phase,
 setup_sha256=hashlib.sha256((folder/'Lord_Death_Unified_NATIVE_SETUP.blend').read_bytes()).hexdigest(),
 sample_sha256=hashlib.sha256((folder/'preview_130.npz').read_bytes()).hexdigest(),
 full_action_complete=False,authorApproved=False,exported=False,installed=False,
 scope='The same first failed phase clears with only contact-solving iterations12->48 changed. This is not complete fall,649-time saved or visual acceptance. All later failures still reject the candidate.')
(here/'PARTIAL_CONTACT_REGRESSION_V1.json').write_text(json.dumps(record,indent=2)+'\n')
print('Partial phase130 regression recorded; complete action still mandatory.')
