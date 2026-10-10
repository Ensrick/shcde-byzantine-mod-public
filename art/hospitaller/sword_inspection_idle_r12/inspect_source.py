"""Read-only inventory and bounded connected elbow-lift audition."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *

scene, rig = open_source()
report = dict(source_sha256=HASH, visible={}, bones={}, lift_trials=[])
for obj in scene.objects:
    if not obj.hide_render or obj.name in GARMENTS or obj.name in ('Foot R1 | mantle', 'Foot R1 | cloak'):
        report['visible'][obj.name] = dict(type=obj.type, parent=obj.parent.name if obj.parent else None,
            parent_type=obj.parent_type, parent_bone=obj.parent_bone,
            vertices=len(obj.data.vertices) if obj.type == 'MESH' else None,
            modifiers=[dict(name=m.name,type=m.type,viewport=m.show_viewport,render=m.show_render) for m in obj.modifiers],
            groups=[g.name for g in obj.vertex_groups] if obj.type == 'MESH' else [],
            shape_keys=list(obj.data.shape_keys.key_blocks.keys()) if obj.type=='MESH' and obj.data.shape_keys else [])
for name in ('RightShoulder','RightArm','RightForeArm','RightHand','Spine2','Neck','Head'):
    bone = rig.pose.bones[P+name]
    report['bones'][name] = dict(head=list(fit.position(rig,bone)),tail=list(fit.position(rig,bone,True)),
        basis=list(bone.rotation_quaternion),world=[list(row) for row in fit.world(rig,bone)])
receipt=json.loads(SOURCE.with_name('fit.json').read_text())
axis=Vector(receipt['r8_sword_axis'])
guard=native.RestGuard(rig)
report['source_anatomy']=guard.check()
for action in bpy.data.actions:
    action.use_fake_user=True
rig.animation_data_clear()
snapshot={b.name:b.rotation_quaternion.copy() for b in rig.pose.bones}
mounts={n:fit.world(rig,rig.pose.bones[P+'RightHand']).inverted()@bpy.data.objects[n].matrix_world for n in SWORD}
for amount in (30,50,70,85,95):
    for bone in rig.pose.bones:
        bone.rotation_quaternion=snapshot[bone.name]
    fit.update()
    upper,lower,hand=[rig.pose.bones[P+'Right'+n] for n in ('Arm','ForeArm','Hand')]
    fit.set_rotation(rig,upper,Quaternion(Vector((1,0,0)),math.radians(-8))@fit.world(rig,upper).to_quaternion())
    lower.rotation_quaternion=lower.rotation_quaternion@Quaternion(Vector((0,0,-1)),math.radians(amount))
    fit.update()
    for name,mount in mounts.items():
        bpy.data.objects[name].matrix_world=fit.world(rig,hand)@mount
    fit.update()
    row=dict(elbow_lift_degrees=amount,hand=list(fit.position(rig,hand)),
             blade_direction=list(fit.world(rig,hand).to_quaternion()@axis))
    try:
        row['anatomy']=guard.check()
        row['actual_contacts']=prior.contacts()
    except Exception as error:
        row['rejection']=str(error)
    report['lift_trials'].append(row)
ROOT.mkdir(parents=True,exist_ok=True)
(ROOT/'source_inventory.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(dict(visible=report['visible'],source_anatomy=report['source_anatomy'],trials=report['lift_trials'])),flush=True)
