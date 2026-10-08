"""Native negative-case proof for the source-only left hinge correction."""
import json,sys
from pathlib import Path
import bpy
from mathutils import Matrix
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H))
from guard_left_bind_hinge import LeftBindHingeGuard,historical as g
K=json.loads(g.KEY.read_bytes())
bpy.ops.wm.open_mainfile(filepath=str(g.SOURCE))
guard=LeftBindHingeGuard(bpy.data.objects[g.RIG_NAME],K)
assert guard.policy_receipt()['policy_sha256']=='280e04bdc83c9469c6e0483e8db3da8043357dcbc88d7726f71b43d0bf7ec4f2'
seed=H.parent/'dig_reset_r34/out/initial_pose_v4.blend'
bpy.ops.wm.open_mainfile(filepath=str(seed))
old=guard.audit(bpy.data.objects[g.RIG_NAME])
assert not old['passed'] and any(f['check']=='native_hinge_plane_error_deg' for f in old['failures'])
native=H/'out/DIAGNOSTIC_TRUE_REST_LEFT.blend';digest=g._sha(native)
bpy.ops.wm.open_mainfile(filepath=str(native))
rig=bpy.data.objects[g.RIG_NAME];pb=rig.pose.bones;W=rig.matrix_world.copy()
natural=guard.audit(rig);assert natural['passed']
world={n:(W@pb[n].matrix).copy() for n in ('upperarm_l','lowerarm_l','hand_l')}
S,E=[world[n].translation for n in ('upperarm_l','lowerarm_l')]
flip=Matrix.Translation(S)@Matrix.Rotation(3.141592653589793,4,(E-S).normalized())@Matrix.Translation(-S)
pb['upperarm_l'].matrix=W.inverted()@flip@world['upperarm_l'];bpy.context.view_layer.update()
for n in ('lowerarm_l','hand_l'):
    pb[n].matrix=W.inverted()@world[n];bpy.context.view_layer.update()
reversed_axis=guard.audit(rig)
assert not reversed_axis['passed']
assert reversed_axis['arms']['l']['native_hinge_plane_error_deg']>179
assert any(f['check']=='native_hinge_plane_error_deg' for f in reversed_axis['failures'])
assert g._sha(native)==digest
result={'scope':'Native read-only refusal proof only. Does not clear the known garment crossings or grant author approval.',
        'guard_script':g._receipt(H/'guard_left_bind_hinge.py'),'script':g._receipt(Path(__file__)),
        'source':g._receipt(g.SOURCE),'source_key':g._receipt(g.KEY),'candidate':g._receipt(native),
        'policy':guard.policy_receipt(),'old_world_Z_fit_refused':old,
        'true_original_bind_hinge_pose_passes_upper_body_only':natural,
        'deliberate_reversed_native_left_hinge_refused':reversed_axis,
        'physical_caps_unchanged':True,'scene_saved':False,'author_approved':False,'installed':False}
target=H/'out/left_hinge_refusal_proof.json';assert not target.exists()
target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print('R35_HINGE_REFUSAL_PROOF',json.dumps({'passed':True,'receipt':g._receipt(target)}),flush=True)
