from pathlib import Path
import bpy,json,hashlib,math
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';W.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rec=json.loads((R/'art/cataphract/review/shared_shield_drop_r72/scene_receipt.json').read_text(encoding='utf-8'))
source=Path(rec['scene']);assert sha(source)==rec['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];names=['upperarm_l','lowerarm_l','hand_l']
def points(r):return [r.matrix_world@r.pose.bones[n].head for n in names]
s,e,w=points(rig);u=(e-s).normalized();f=(w-e).normalized()
baseline={'points':dict(zip(names,[list(x) for x in [s,e,w]])),'flex_deg':math.degrees(u.angle(f)),'lengths':[(e-s).length,(w-e).length],
 'left_constraints':{n:[{'name':c.name,'type':c.type} for c in rig.pose.bones[n].constraints] for n in names},
 'left_basis':{n:list(map(list,rig.pose.bones[n].matrix_basis)) for n in names},
 'left_rest':{n:list(map(list,rig.data.bones[n].matrix_local)) for n in names}}
before=set(bpy.data.objects);p=R/'art/shared_humanoid/assets/UAL2_Standard.glb';assert sha(p)=='8cee20ab1bc55130092447e810e26df22dd2803eccc54f52137a7d54d7ab88a8'
bpy.ops.import_scene.gltf(filepath=str(p));donor=next(o for o in set(bpy.data.objects)-before if o.type=='ARMATURE')
action=next(a for a in bpy.data.actions if a.name=='Idle_Shield_Loop');donor.animation_data_create().action=action
if action.slots:donor.animation_data.action_slot=action.slots[0]
bpy.context.scene.frame_set(12);bpy.context.view_layer.update()
s,e,w=points(donor);u=(e-s).normalized();f=(w-e).normalized();n=u.cross(f).normalized()
reference={'action':action.name,'frame':12,'flex_deg':math.degrees(u.angle(f)),
 'points':dict(zip(names,[list(x) for x in [s,e,w]])),
 'hinge_upper_local':list((donor.matrix_world@donor.pose.bones[names[0]].matrix).to_3x3().inverted()@n),
 'hinge_lower_local':list((donor.matrix_world@donor.pose.bones[names[1]].matrix).to_3x3().inverted()@n),
 'rest_orientation_error_deg':{n:math.degrees(donor.data.bones[n].matrix_local.to_quaternion().rotation_difference(rig.data.bones[n].matrix_local.to_quaternion()).angle) for n in names},
 'pose_basis':{b.name:list(map(list,b.matrix_basis)) for b in donor.pose.bones}}
(H/'baseline_and_reference.json').write_text(json.dumps({'source_scene':str(source),'source_sha256':rec['scene_sha256'],'baseline':baseline,'reference_source':str(p.relative_to(R)),'reference_sha256':sha(p),'reference':reference,'scope':'Single human-authored shield-pose anatomy reference; not a complete mounted animation transfer.'},indent=2)+'\n',encoding='utf-8')
print('## R81 baseline flex',baseline['flex_deg'],'source flex',reference['flex_deg'],'hinge upper',reference['hinge_upper_local'],flush=True)
