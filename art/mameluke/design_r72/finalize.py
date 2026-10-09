"""Bake the centered native lance release; original approved shield is unchanged."""
from pathlib import Path
import sys,json,hashlib
import bpy,numpy as np
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;B=json.loads((H/'loadout_receipt.json').read_text());P=json.loads((H/'props_recipe.json').read_text());O=Path(B['scene']).parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(B['scene'])==B['sha256'] and sha(P['raw'])==P['raw_sha256']
bpy.ops.wm.open_mainfile(filepath=B['scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
lance=bpy.data.objects[B['lance']];first=lance.matrix_world.copy();raw=np.load(P['raw']);track=raw['sabre'];center=Vector(raw['sabre_center'])
lance.animation_data_clear();lance.parent=None;lance.rotation_mode='QUATERNION';prev=None
for f in range(1,234):
 m=Matrix(track[min(f,193)-1])@Matrix.Translation(-center)@first
 lance.matrix_world=m
 if prev:lance.rotation_quaternion.make_compatible(prev)
 prev=lance.rotation_quaternion.copy()
 for prop in ['location','rotation_quaternion','scale']:lance.keyframe_insert(prop,frame=f)
# Integer physical proxy matrices cannot reproduce the continuously evaluated
# parent hand at half phases. Preserve the actual calibrated palm before the
# release transition with dense native quarter keys; no re-solve or finger edit.
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];mount=Matrix(B['hand_mount']);palm=Vector(B['palm_local']);station=Vector((0,0,B['station']));maximum=0.
for f in np.arange(1,P['release']-.999,.25):
 s.frame_set(int(f),subframe=float(f)%1);bpy.context.view_layer.update();hand=rig.matrix_world@rig.pose.bones['hand_r'].matrix
 before=lance.matrix_world@station;expected=hand@palm;maximum=max(maximum,(before-expected).length)
 lance.matrix_world=hand@mount;bpy.context.view_layer.update();lance.location+=expected-(lance.matrix_world@station)
 for prop in ['location','rotation_quaternion','scale']:lance.keyframe_insert(prop,frame=float(f))
for fc in lance.animation_data.action.fcurves:
 for k in fc.keyframe_points:k.interpolation='LINEAR'
s.frame_set(1);bpy.context.view_layer.update();out=O/'Mameluke_R72_Ordinary_Lance_Death_Early_Release_Dense_Grip_Raw_Review.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
rec=dict(B);rec.update(scene=str(out),sha256=sha(out),loadout_scene_sha256=B['sha256'],physics_raw_sha256=P['raw_sha256'],
 release=P['release'],attached_native_key_step=.25,attached_key_end=P['release']-1,maximum_attached_reseat_m=maximum,
 loadout='Plain Arabic lance, Seljuk shield, saber stowed; original approved shield drop preserved',status='PROPOSED; saved native checks and visual review pending')
(H/'scene_receipt.json').write_text(json.dumps(rec,indent=2),encoding='utf-8')
print('## new lance native release baked',out,flush=True)
