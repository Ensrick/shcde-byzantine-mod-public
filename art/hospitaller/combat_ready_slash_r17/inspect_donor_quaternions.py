"""Read actual imported original donor channels near the failed angular phases."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common_r17 import *

bpy.ops.import_scene.gltf(filepath=str(DONOR))
rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
action=bpy.data.actions['Sword_Attack']
prior.ac.play(rig,action)
bag=prior.ac.channelbag(action,action.slots[0])
curves=[]
for c in bag.fcurves:
    if 'upperarm_r' in c.data_path or 'clavicle_r' in c.data_path:
        curves.append(dict(path=c.data_path,index=c.array_index,keys=[list(k.co) for k in c.keyframe_points],
            interpolation=[k.interpolation for k in c.keyframe_points]))
rows=[]
previous=None
for f in np.arange(0,46.01,.5):
    frame(float(f))
    bones={n:dict(q=list(rig.pose.bones[n].rotation_quaternion),norm=rig.pose.bones[n].rotation_quaternion.magnitude)
        for n in ('upperarm_r','lowerarm_r','clavicle_r','spine_03','pelvis')}
    direction=(fit.position(rig,rig.pose.bones['lowerarm_r'])-fit.position(rig,rig.pose.bones['upperarm_r'])).normalized()
    rows.append(dict(frame=float(f),bones=bones,direction=list(direction),
        direction_step=math.degrees(direction.angle(previous)) if previous else 0))
    previous=direction
dump(ROOT/'original_donor_quaternions.json',dict(source_sha256=DONOR_SHA,curves=curves,rows=rows))
print(json.dumps(sorted(rows,key=lambda r:r['direction_step'],reverse=True)[:5]),flush=True)
