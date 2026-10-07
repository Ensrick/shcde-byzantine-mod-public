"""Read-only geometry/FK record of the approved p14 checkpoint."""
import bpy, json
from pathlib import Path
from mathutils import Vector
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
W = rig.matrix_world
names = ['pelvis','spine_01','spine_02','spine_03','neck_01','Head']
names += [p+s for s in 'lr' for p in ('clavicle_','upperarm_','lowerarm_','hand_','thigh_','calf_','foot_')]
data = {'heads': {n: list((W @ rig.pose.bones[n].matrix).translation) for n in names},
        'scales': {n: list(rig.pose.bones[n].scale) for n in names},
        'objects': [o.name for o in bpy.data.objects if o.type == 'MESH'],
        'rest_lengths': {s: [(rig.data.bones['lowerarm_'+s].head_local-rig.data.bones['upperarm_'+s].head_local).length,
                            (rig.data.bones['hand_'+s].head_local-rig.data.bones['lowerarm_'+s].head_local).length] for s in 'lr'}}
out = Path(__file__).parent/'out'
out.mkdir(exist_ok=True)
(out/'baseline_fk.json').write_text(json.dumps(data, indent=2))
print(json.dumps(data), flush=True)
