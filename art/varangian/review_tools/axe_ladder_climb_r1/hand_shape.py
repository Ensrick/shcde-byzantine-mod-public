"""Actual evaluated hand-local skin, using the accepted normal fist."""
import bpy,sys,json,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
x=json.loads((S/'manifest.json').read_text());restore=json.loads((S/'hand_restore.json').read_text())
def hand():
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];arms=bpy.data.objects['Male_Peasant_Arms']
    groups={g.index for g in arms.vertex_groups if g.name.endswith('_l') and g.name.startswith(('hand','index','middle','ring','pinky','thumb'))}
    ev=arms.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh();inv=(rig.matrix_world@rig.pose.bones['hand_l'].matrix).inverted()
    points=np.array([inv@(ev.matrix_world@v.co) for v in mesh.vertices if sum(g.weight for g in v.groups if g.group in groups)>.99999]);ev.to_mesh_clear()
    assert len(points)==1018,len(points)
    return points
bpy.ops.wm.open_mainfile(filepath=restore['normal_source'],load_ui=False);bpy.context.scene.frame_set(0);bpy.context.view_layer.update();normal=hand()
bpy.ops.wm.open_mainfile(filepath=x['candidate'],load_ui=False);rows=[]
for f in [0,36,72,108,144]:
    bpy.context.scene.frame_set(f);bpy.context.view_layer.update();p=hand();error=float(np.max(np.linalg.norm(normal-p,axis=1)))
    rows.append(dict(frame=f,normal_hand_local_skin_error_m=error));assert error<1e-5,error
record('hand_shape.json',dict(candidate_sha256=x['candidate_sha256'],normal_source_sha256=restore['normal_source_sha256'],left_hand_vertices=1018,rows=rows,passed=True,limits='Five actual equipped skin phases; verifies normal hand shape, not palm/rung grasp force or clinical anatomy. Climbing wrist motion unchanged.'))
print('NORMAL1018_HAND_VERTICES_VERIFIED',max(q['normal_hand_local_skin_error_m'] for q in rows),flush=True)
