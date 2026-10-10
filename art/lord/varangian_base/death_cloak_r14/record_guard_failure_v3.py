"""Freeze the sole double-surface proxy failure and its geometry diagnosis."""
from pathlib import Path
import json,hashlib
here=Path(__file__).parent
root=Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14')
folder=root/'guard_only_v1'
failure=json.loads((folder/'rejection.json').read_text())
assert failure['state']=='REJECTED' and failure['frame']==250
assert failure['crossings']=={'Lord_Helmet_Cylinder.001':252}
assert not (folder/'Lord_Death_Unified_R14.blend').exists()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
files=[p for p in folder.iterdir() if p.is_file() and (p.suffix=='.json' or p.name in ['effective_recipe.py','Lord_Death_Unified_NATIVE_SETUP.blend','preview_250.npz'])]
record=dict(state='REJECTED',case='guard_only_v1',failure=failure,authorApproved=False,fullCandidateSaved=False,
 artifacts={p.name:sha(p) for p in files},
 diagnostic_finding='Private solidified helmet has two separate positive closed nested components. Only one covers all2606 rendered source vertex/face-centroid samples; the other is wholly inside it with no surface crossings.',
 causal_status='Redundant nested collision surface reproduced. Whether removing it repairs the full death action is unproven.',
 next_candidate='outer_guard_v1',scope='Death cloak only; source body/actions/art and approved idle untouched. No sprites/export/install.')
(here/'REJECTED_GUARD_ONLY_V1.json').write_text(json.dumps(record,indent=2)+'\n')
print('Preserved rejected double-surface proxy case.')
