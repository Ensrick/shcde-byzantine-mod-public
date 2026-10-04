import bpy, numpy as np, json, hashlib
from pathlib import Path

here=Path(__file__).resolve().parent
m=json.loads((here/'manifest.json').read_text())
p=Path(m['candidate'])
assert hashlib.sha256(p.read_bytes()).hexdigest()==m['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));bpy.context.view_layer.update()
source=bpy.data.objects[m['original_helmet']]
candidate=bpy.data.objects[m['active_helmet']]
relative=candidate.matrix_world.to_3x3() @ source.matrix_world.to_3x3().inverted()
sv=np.linalg.svd(np.array(relative),compute_uv=False)
assert np.max(np.abs(sv-m['uniform_scale']))<1e-6
assert np.linalg.det(np.array(relative))>0
assert source.data==candidate.data
assert not candidate.hide_render and source.hide_render
assert 'R6_Rejected_Proportion_Comparison' not in bpy.data.objects
(here/'saved_check.json').write_text(json.dumps({
 'candidate_sha256':m['candidate_sha256'], 'relative_singular_values':sv.tolist(),
 'uniform_scale':m['uniform_scale'], 'original_mesh_uv_materials_shared':True,
 'candidate_visible_original_hidden':True, 'review_proxy_absent':True
},indent=2))
print('## Saved candidate preserves original helmet proportions',sv.tolist(),flush=True)
