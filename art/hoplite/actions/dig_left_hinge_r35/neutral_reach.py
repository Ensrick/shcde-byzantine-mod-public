"""Read-only forearm-neutral witnesses for current intact fist contacts."""
import json, math, sys
from pathlib import Path
import bpy
from mathutils import Matrix, Vector
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent / 'dig_arm_push_r26'))
from arm_solver import hand_axes
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
pb, W = rig.pose.bones, rig.matrix_world
tool = bpy.data.objects['B3_Shovel'].matrix_world.copy()
hand = W @ pb['hand_l'].matrix
rel = tool.inverted() @ hand
axes = hand_axes(rig, 'l')
S = (W @ pb['upperarm_l'].matrix).translation.copy()
L = (W @ rig.data.bones['hand_l'].head_local - W @ rig.data.bones['lowerarm_l'].head_local).length
rows = []
for turn in [0, -45, -90, -135]:
    Mh = tool @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ rel
    f = (Mh.to_3x3() @ axes[0]).normalized()
    n = (Mh.to_3x3() @ axes[2]).normalized()
    E = Mh.translation - f * L
    rows.append({'turn': turn, 'S': list(S), 'W': list(Mh.translation), 'finger_direction': list(f),
                 'palm_normal': list(n), 'neutral_elbow': list(E), 'required_upper_length': (E-S).length,
                 'SW_length': (Mh.translation-S).length})
print('NEUTRAL_REACH', json.dumps(rows), flush=True)
key=json.loads((H.parents[3]/'art/hoplite/review/dig_motion_r21/protected_baseline_key.json').read_bytes())
pb['clavicle_l'].matrix_basis=Matrix(key['basis']['clavicle_l'])
bpy.context.view_layer.update()
print('CLAV_SOURCE_BASE_S', list((W@pb['upperarm_l'].matrix).translation), flush=True)
(H/'out/neutral_reach.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8')
