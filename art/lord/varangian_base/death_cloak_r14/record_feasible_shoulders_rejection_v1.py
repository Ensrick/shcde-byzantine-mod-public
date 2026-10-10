"""Preserve the failed exact43/support-only native test."""
from pathlib import Path
import json,hashlib
here=Path(__file__).parent;root=Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14');folder=root/'feasible_shoulders_v1'
failure=json.loads((folder/'rejection.json').read_text());assert failure['frame']==130 and failure['crossings']=={'Lord_Helmet_Cylinder.001':12}
assert not (folder/'Lord_Death_Unified_R14.blend').exists()
files=[p for p in folder.iterdir() if p.is_file() and p.suffix in ['.json','.npz','.blend','.py']]
preflights={name:json.loads((root/name/'preflight.json').read_text()) for name in ['fixed_collar_preflight_v1','fixed_collar_polygons_v2','shoulder43_polygons_v2']}
record=dict(state='REJECTED',failure=failure,authorApproved=False,fullCandidateSaved=False,
 artifacts={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
 fixed_face_input_checks={name:dict(sha256=hashlib.sha256((root/name/'preflight.json').read_bytes()).hexdigest(),unsafe_pose_count=len(r['unsafe'])) for name,r in preflights.items()},
 finding='Removing infeasible neck spans and fixing43 supports alone does not repair loose-cloth collision at130. Native shell contacts12 remain; no complete action.',
 next_trial='Same feasible43 geometry/support setup with48 contact iterations; earlier48 test cleared130 but retained the infeasible neck arrangement.',
 scope='Private rejected test only; protected source body/action/gear and earlier approvals unchanged. No sprites/export/install.')
(here/'REJECTED_FEASIBLE_SHOULDERS_V1.json').write_text(json.dumps(record,indent=2)+'\n');print('Failed43-support test preserved.')
