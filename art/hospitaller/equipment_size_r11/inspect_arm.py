"""Read-only native arm-axis probe; no retargeting or source writes."""
import json
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion,Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from equipment_source import prior,SOURCE,HASH

assert prior.sha(SOURCE)==HASH
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
bpy.context.scene.frame_set(270)
rig = bpy.data.objects['Templar']
for role in ('Arm','ForeArm','Hand'):
    bone = rig.pose.bones[prior.P+'Right'+role]
    print('AXIS',role,list((bone.tail-bone.head).normalized()),list(bone.rotation_quaternion),flush=True)
lower = rig.pose.bones[prior.P+'RightForeArm']
source = lower.rotation_quaternion.copy()
for angle in (-5,5,10):
    lower.rotation_quaternion = source @ Quaternion(Vector((0,0,1)),angle*.0174532925199433)
    prior.fit.update()
    print('ELBOW PROBE',angle,'hand',list(prior.fit.position(rig,rig.pose.bones[prior.P+'RightHand'])),
          prior.native.observation(rig,prior.native.RestGuard(rig,[0,0,-1]).calibration),flush=True)
lower.rotation_quaternion = source
prior.fit.update()
hand = rig.pose.bones[prior.P+'RightHand']
mounts = {n:prior.fit.world(rig,hand).inverted() @ bpy.data.objects[n].matrix_world for n in prior.SWORD}
upper = rig.pose.bones[prior.P+'RightArm']
turn = Quaternion(Vector((1,0,0)),4*.0174532925199433) @ Quaternion(Vector((0,1,0)),-5*.0174532925199433) @ Quaternion(Vector((0,0,1)),25*.0174532925199433)
prior.fit.set_rotation(rig,upper,turn @ prior.fit.world(rig,upper).to_quaternion())
for name,mount in mounts.items():
    bpy.data.objects[name].matrix_world = prior.fit.world(rig,hand) @ mount
prior.fit.update()
cloak = bpy.data.objects['R6 | fitted static cloak']
print('CLOAK MODS',[(m.type,m.show_viewport,m.show_render) for m in cloak.modifiers],flush=True)
cp,cf = prior.fit.evaluated(cloak)
for name in prior.SWORD:
    op,of = prior.fit.evaluated(bpy.data.objects[name])
    pairs = prior.fit.crossings(op,of,cp,cf)
    points = [cp[k] for _,b in pairs for k in cf[b]]
    print('CROSSINGS',name,len(pairs),'cloth patch bounds',
          [[min(v[i] for v in points),max(v[i] for v in points)] for i in range(3)] if points else [],flush=True)
print('CONTACTS',prior.contacts(),flush=True)
