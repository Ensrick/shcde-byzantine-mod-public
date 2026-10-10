"""Freeze the outer-only failure and raw triangle evidence."""
from pathlib import Path
import json,hashlib
here=Path(__file__).parent;root=Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14');folder=root/'outer_guard_v1'
failure=json.loads((folder/'rejection.json').read_text());assert failure['frame']==180 and failure['crossings']=={'Lord_Helmet_Cylinder.001':12}
contacts=json.loads((folder/'outer_contact_180.json').read_text());assert contacts['raw_helmet_pairs']==contacts['raw_guard_pairs']==4
assert contacts['guard_source_pairs']==0 and all(abs(p['guard_winding'])<.5 and p['nearest_guard_distance_m']>.005 for p in contacts['contact_vertices'])
assert not (folder/'Lord_Death_Unified_R14.blend').exists()
files=[p for p in folder.iterdir() if p.is_file() and (p.suffix=='.json' or p.name in ['effective_recipe.py','Lord_Death_Unified_NATIVE_SETUP.blend','preview_180.npz'])]
record=dict(state='REJECTED',case='outer_guard_v1',failure=failure,contact_diagnosis=contacts,authorApproved=False,fullCandidateSaved=False,
 artifacts={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
 hypothesis='A free collar triangle crosses helmet although its three sampled vertices lie outside. Extra local native collision samples may prevent this; not yet a proven correction.',
 next_candidate='refined_patch_v1',scope='Original visible body/actions/assets unchanged. Numerical setup proof does not establish complete cloth success; no sprite/export/install.')
(here/'REJECTED_OUTER_GUARD_V1.json').write_text(json.dumps(record,indent=2)+'\n')
print('Preserved outer-only failure and native collar triangle diagnosis.')
