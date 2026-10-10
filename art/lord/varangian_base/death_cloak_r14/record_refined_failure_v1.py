"""Preserve the rejected local-refinement native case, not a proposal."""
from pathlib import Path
import json,hashlib
here=Path(__file__).parent;folder=Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14/refined_patch_v1')
failure=json.loads((folder/'rejection.json').read_text());assert failure['frame']==140 and failure['crossings']=={'Lord_Helmet_Cylinder.001':8}
assert not (folder/'Lord_Death_Unified_R14.blend').exists()
files=[p for p in folder.iterdir() if p.is_file() and (p.suffix=='.json' or p.name in ['effective_recipe.py','Lord_Death_Unified_NATIVE_SETUP.blend','preview_140.npz','refined_physical_input.npz'])]
record=dict(state='REJECTED',case='refined_patch_v1',failure=failure,authorApproved=False,fullCandidateSaved=False,
 artifacts={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
 finding='Local collar subdivision alone does not repair the complete fall. Input goals/topology/initial shell gates passed; full native still fails helmet contact.',
 next_candidate='refined_light_v1',scope='Controlled per-vertex mass-only test on frozen refined route. No proven repair, original body/action unchanged, no sprites/export/install.')
(here/'REJECTED_REFINED_PATCH_V1.json').write_text(json.dumps(record,indent=2)+'\n')
print('Preserved local refinement failure.')
