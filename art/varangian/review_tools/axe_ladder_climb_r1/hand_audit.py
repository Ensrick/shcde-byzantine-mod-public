"""Compare the climb fists with the latest approved normal-hand appearance."""
import bpy,sys,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
appearance=R/'art/varangian/review/axe_combat_idle_r1/candidate_a.blend'
assert sha(appearance)=='b7d380a4275afd75774680b5fb13d91f7fc15994d4822b608dfabea80006bed8'
def capture(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False);bpy.context.scene.frame_set(0);bpy.context.view_layer.update()
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];arms=bpy.data.objects['Male_Peasant_Arms']
    return {b.name:b.matrix_basis.copy() for b in rig.pose.bones if b.name.startswith(('hand_','index_','middle_','pinky_','ring_','thumb_'))},[(tuple(v.co),[(g.group,g.weight) for g in v.groups]) for v in arms.data.vertices]
a,av=capture(SOURCE);b,bv=capture(appearance)
finger_errors={n:max(abs(v-w) for ar,br in zip(m,b[n]) for v,w in zip(ar,br)) for n,m in a.items() if not n.startswith('hand_')}
wrists={n:math.degrees(a[n].to_quaternion().rotation_difference(b[n].to_quaternion()).angle) for n in ['hand_l','hand_r']}
record('hand_audit.json',dict(normal_hand_source=str(appearance),normal_hand_sha256=sha(appearance),source_climb_sha256=SOURCE_SHA,
    original_arm_vertices_weights_equal=av==bv,finger_basis_max_error=max(finger_errors.values()),finger_basis_differences={n:v for n,v in finger_errors.items() if v>2e-6},
    wrist_action_specific_difference_deg=wrists,limits='Different climbing wrist orientations are not automatically deformity; inspect the actual rendered free climbing hands. No clinical anatomy certification.'))
print('FINGER_AUDIT',max(finger_errors.values()),'ARM_GEOMETRY_EQUAL',av==bv,'WRISTS',wrists,flush=True)
