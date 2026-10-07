"""Reopen the native review and check protected data and depth nodes."""
import importlib.util,json,hashlib
from pathlib import Path
import bpy
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('preserve_r65',HERE/'preservation.py')
preserve=importlib.util.module_from_spec(sp);sp.loader.exec_module(preserve)
receipt=json.loads((HERE/'render_checks.json').read_text())['native']
candidate=Path(receipt['candidate'])
assert hashlib.sha256(candidate.read_bytes()).hexdigest()==receipt['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(candidate))
actual=preserve.fingerprint()
print('Native protected data captured',flush=True)
assert actual['geometry_bindings_pose_actions_and_packed_images_sha256']==receipt['protected']['geometry_bindings_pose_actions_and_packed_images_sha256']
cloth=[n for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes if n.name.startswith('Team_Cloth_Depth_R65')]
shield=[n for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes if n.name=='Team_Shield_Depth_R65']
assert cloth and shield
assert all(abs(n.inputs[2].default_value[0]-.72)<1e-6 for n in cloth)
assert all(abs(n.inputs[2].default_value[0]-.16/.67)<1e-6 for n in shield)
summary={k:v for k,v in receipt['protected'].items() if k!='components'}
(HERE/'native_checks.json').write_text(json.dumps({'reopened':True,'candidate_sha256':receipt['candidate_sha256'],'protected':summary,'cloth_depth_nodes':len(cloth),'shield_depth_nodes':len(shield),'scope':'Stored geometry, UVs, weights, face material indices, transforms, rest/pose bones, action keyframes and packed images preserved across albedo edits and native save/reopen.'},indent=2)+'\n')
