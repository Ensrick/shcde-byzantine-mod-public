import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
import beard_variant
manifest=json.loads((HERE/'manifest.json').read_text())
assert sha(CANDIDATE)==manifest['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(DONOR));donor={n:digest(mesh_state(bpy.data.objects[n])) for n in BODY}
bpy.ops.wm.open_mainfile(filepath=str(CANDIDATE));objects=[o for o in bpy.data.objects if o.name not in BODY+REMOVE]
checks={'reopened_exact_donor_meshes_uv_weights':all(digest(mesh_state(bpy.data.objects[n]))==v for n,v in donor.items()),'protected_assembly_unchanged':beard_variant.protected_digest(objects)==manifest['protected_sha256'],'all_saved_animation_curves_unchanged':action_digest()==manifest['source_actions_sha256'],'no_hoplite_beard': 'Hoplite_CC0_Black_Beard' not in bpy.data.objects,'no_old_collar_or_skirt_liner':all(n not in bpy.data.objects for n in REMOVE)}
assert all(checks.values()),checks
(HERE/'saved_checks.json').write_text(json.dumps(checks,indent=2));print('## saved checks',checks,flush=True)
