"""Reconstruct recorded kit state on the final unchanged body, not original bytes.

blender -b FINAL_UNIT.blend -P replay_equipment_trial.py -- OLD_TRANSFER.json NEW.blend
"""
import bpy,json,sys
from pathlib import Path
from mathutils import Matrix
receipt,destination=sys.argv[sys.argv.index('--')+1:];r=json.loads(Path(receipt).read_bytes());dest=Path(destination).resolve();assert not dest.exists();rig=bpy.data.objects[r['rig']];scene=bpy.context.scene;mounts={n:Matrix(m) for n,m in r['spine_mounts'].items()}
for n in mounts:
 o=bpy.data.objects[n];o.animation_data_clear();o.parent=None;o.rotation_mode='QUATERNION'
previous={}
for f in range(1,386):
 scene.frame_set(f);spine=rig.matrix_world@rig.pose.bones['spine_02'].matrix
 for n,m in mounts.items():
  o=bpy.data.objects[n];o.matrix_world=spine@m
  if n in previous and o.rotation_quaternion.dot(previous[n])<0:o.rotation_quaternion.negate()
  previous[n]=o.rotation_quaternion.copy()
  for p in ('location','rotation_quaternion','scale'):o.keyframe_insert(p,frame=f)
for n in mounts:
 for fc in bpy.data.objects[n].animation_data.action.fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
scene.frame_set(1);dest.parent.mkdir(parents=True,exist_ok=True);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
