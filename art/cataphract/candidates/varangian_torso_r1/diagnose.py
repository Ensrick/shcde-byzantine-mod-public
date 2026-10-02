"""Diagnose the rejected first native bake in the saved scene."""
import sys,json
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/varangian_torso_r1'
sys.path.insert(0,str(R/'art/tools'));import gear_kit as gk,anim_cookbook as ac
native=bpy.data.objects['Cataphract_Native_Cloth_Cloak_R1'];tt=native.parent
print('## transforms',{'turntable':list(map(list,tt.matrix_world)),'native':list(map(list,native.matrix_world))},flush=True)
with np.load(OUT/'_work/native_cloak_idle_raw.npz') as data:
 rest=data['rest'];raw=data['raw'];print('## cape bounds',{'rest':[rest.min(0).tolist(),rest.max(0).tolist()],'raw':[raw.min((0,1)).tolist(),raw.max((0,1)).tolist()]},flush=True)
for frame in (1,4,34):
 bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
 for ob in bpy.context.scene.objects:
  if not ob.name.startswith('Native_cloak_collider_'):continue
  q,t=ac.world_mesh(ob)
  print('## collider bounds',frame,ob.name,len(q),q.min(0).tolist(),q.max(0).tolist(),[(k.name,k.value) for k in ob.data.shape_keys.key_blocks],flush=True)
cam=gk.ensure_camera('Native_cloak_fail_diagnostic')
for f in (5,7):
 tt.rotation_euler.z=np.radians((3-f)*45);bpy.context.view_layer.update()
 head=bpy.data.objects['Shared_Humanoid_CC0_Rig'];target=head.matrix_world@head.pose.bones['spine_03'].head
 gk.aim_camera(cam,target,Vector((0,.8660254,-.5)),1.65);bpy.context.view_layer.update()
 gk.render_png(cam,str(OUT/f'_work/rejected_cloth_f{f}.png'),(480,480))
