"""Read-only motion/chain measurement of the exact complete R142 native source."""
import sys,json,math,hashlib
from pathlib import Path
import bpy,numpy as np
from mathutils import Quaternion
O=Path(__file__).resolve().parent;R=O.parents[3];W=O/'_work';W.mkdir(exist_ok=True)
sys.path.insert(0,str(R/'art/border_rider/review/spear_movement_transition_r142'))
import prepare_native as n
rec=json.loads((R/'art/border_rider/review/spear_movement_transition_r142/entry_gallop_stop_native_receipt.json').read_text(encoding='utf-8'))
p=R/rec['candidate'];assert n.sha(p)==rec['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));rig=bpy.data.objects[n.RIG]
names=['root','pelvis','spine_01','spine_02','spine_03','neck_01','Head','clavicle_r','upperarm_r','lowerarm_r','hand_r']
assert all(name in rig.pose.bones for name in names)
inventory={name:{'parent':rig.pose.bones[name].parent.name if rig.pose.bones[name].parent else None,'rotation_mode':rig.pose.bones[name].rotation_mode,
    'rest_matrix':list(map(list,rig.pose.bones[name].bone.matrix_local)),'constraints':[(c.name,c.type) for c in rig.pose.bones[name].constraints]} for name in names}
rows=[]
for f in range(1,146):
    n.frame(f);out={'frame':f,'time_s':(f-1)/30,'bones':{}}
    for name in names:
        b=rig.pose.bones[name];m=rig.matrix_world@b.matrix
        out['bones'][name]={'world_head':list(m.translation),'world_quaternion':list(m.to_quaternion()),'world_euler_deg':[math.degrees(v) for v in m.to_euler('XYZ')],
            'basis_euler_deg':[math.degrees(v) for v in b.matrix_basis.to_euler('XYZ')],'basis_location':list(b.location),'scale':list(b.scale)}
    rows.append(out)
summary={}
for name in names:
    values=np.array([row['bones'][name]['world_euler_deg'] for row in rows[42:90]])
    pos=np.array([row['bones'][name]['world_head'] for row in rows[42:90]])
    summary[name]={'gallop_world_euler_range_deg':np.ptp(values,axis=0).tolist(),'gallop_world_position_range_m':np.ptp(pos,axis=0).tolist(),
        'first_basis_euler_deg':rows[42]['bones'][name]['basis_euler_deg']}
result={'schema':'r143-read-only-spine-inspection/1','source':rec['candidate'],'source_sha256':rec['candidate_sha256'],'bone_names':[b.name for b in rig.pose.bones],'bones':inventory,'summary':summary,'samples':rows}
(O/'source_motion_inspection.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
print('## R143 SOURCE MOTION',json.dumps(summary),flush=True)
assert n.sha(p)==rec['candidate_sha256']
