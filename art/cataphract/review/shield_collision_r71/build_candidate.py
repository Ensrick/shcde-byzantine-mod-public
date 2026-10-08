"""Bake reviewed native Bullet samples onto original rigid shield carrier only."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from intake import *
import bpy,numpy as np
from mathutils import Matrix
shape='teardrop' if '--teardrop' in sys.argv else 'round'
assert sha(S)=='4b152ff9a2b898924c62b4d8a8af2c7147feafd51c371774734280f3b374ea86'
rawpath=W/(shape+'_candidate_raw.npz');raw=np.load(rawpath)
bpy.ops.wm.open_mainfile(filepath=str(S));s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
entry=None
if shape=='teardrop':
 from mount_teardrop import mount
 parts,entry=mount()
else:parts=[o for o in s.objects if not o.hide_render and not o.hide_get() and 'Cataphract_Round_' in o.name]
carrier=bpy.data.objects['Cataphract_Shield'];first=carrier.matrix_world.copy();carrier.animation_data_clear();carrier.parent=None;carrier.rotation_mode='QUATERNION';previous=None
for f in range(1,194):
 carrier.matrix_world=Matrix(raw['world'][f-1])@Matrix.Translation(-raw['center'])@first
 if previous is not None and carrier.rotation_quaternion.dot(previous)<0:carrier.rotation_quaternion.negate()
 previous=carrier.rotation_quaternion.copy() # antipodal quaternions must interpolate on the short arc
 for prop in ['location','rotation_quaternion','scale']:carrier.keyframe_insert(prop,frame=f)
for fc in carrier.animation_data.action.fcurves:
 for k in fc.keyframe_points:k.interpolation='LINEAR'
assert s.rigidbody_world is None
s.frame_start=1;s.frame_end=193;s.frame_set(1);bpy.context.view_layer.update()
dest=W/('Cataphract_'+shape.title()+'_Shield_Death_R71_Preview.blend')
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
rec={'scene':str(dest),'sha256':sha(dest),'source':str(S),'source_sha256':sha(S),'shape':shape,'shield_parts':[o.name for o in parts],'shield_source':entry,'native_physics_raw':str(rawpath),'native_physics_raw_sha256':sha(rawpath),'frames':[1,193],'fps':40,'attachment':'shield comes loose at frame15; attachment choice and full review pending','allowed_changes':'Rigid shield carrier trajectory; teardrop appends accepted shield geometry only. Original whole fall/rig poses/fists/garments/lance/arrow/blood/materials protected.','status':'PROPOSED; saved-file contact and whole-action visual checks required','installed':False}
(H/(shape+'_scene_receipt.json')).write_text(json.dumps(rec,indent=2),encoding='utf-8')
print('## saved candidate',shape,rec['sha256'],flush=True)
