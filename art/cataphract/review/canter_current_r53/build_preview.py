"""Save an actual animated offline assembly, not a static physics-proxy scene."""
import bpy,json,sys,numpy as np
from pathlib import Path
from mathutils import Matrix
H=Path(__file__).resolve().parent
recipe=H/'render.py';text=recipe.read_text();marker="probe='--probe' in sys.argv"
assert text.count(marker)==1
ns={'__file__':str(recipe),'__name__':'r50_preview_setup'}
exec(compile(text[:text.index(marker)],str(recipe),'exec'),ns)
scene=ns['scene'];rig=ns['rig'];horse=ns['horse'];d=ns['d'];W=ns['W'];c=ns['c']
props=[rig,bpy.data.objects['Cataphract_Shield'],bpy.data.objects['Cataphract_Cloak_Brooch']]
states=[];expected=[]
for phase in range(33):
 ns['update'](phase)
 states.append({'objects':{o.name:o.matrix_basis.copy() for o in props},'bones':{b.name:b.matrix_basis.copy() for b in rig.pose.bones}})
 expected.append({o.name:{b.name:(o.matrix_world@b.matrix).copy() for b in o.pose.bones} for o in [rig,horse]})
def key_matrix(ob,m,frame):
 # Keep native modes, especially the guarded XYZ anatomical controls.
 ob.matrix_basis=m
 rot='rotation_quaternion' if ob.rotation_mode=='QUATERNION' else 'rotation_axis_angle' if ob.rotation_mode=='AXIS_ANGLE' else 'rotation_euler'
 for prop in ['location',rot,'scale']:ob.keyframe_insert(prop,frame=frame)
for phase,s in enumerate(states):
 for o in props:key_matrix(o,s['objects'][o.name],phase)
 for name,m in s['bones'].items():key_matrix(rig.pose.bones[name],m,phase)
for ob in ns['garments'].values():
 ob.shape_key_add(name='Basis')
 for phase in range(33):
  key=ob.shape_key_add(name=f'R50_Native_Loop_{phase:02d}');key.data.foreach_set('co',ns['raw'][next(n for n,v in ns['garments'].items() if v==ob)][phase].ravel())
  for f,value in sorted({0:0.,32:0.,max(0,phase-1):0.,min(32,phase+1):0.,phase:1.}.items()):key.value=value;key.keyframe_insert('value',frame=f)
  key.value=0
 for fc in ob.data.shape_keys.animation_data.action.fcurves:
  for kp in fc.keyframe_points:kp.interpolation='LINEAR'
  fc.modifiers.new('CYCLES')
for name,(trim,boundary) in ns['edges'].items():
 trim.shape_key_add(name='Basis')
 # A border is sampled from exactly the same replay used for the review.
 for phase in range(33):
  ns['update'](phase)
  key=trim.shape_key_add(name=f'R50_Edge_Loop_{phase:02d}');key.data.foreach_set('co',np.array([list(v.co) for v in trim.data.vertices]).ravel())
  for f,value in sorted({0:0.,32:0.,max(0,phase-1):0.,min(32,phase+1):0.,phase:1.}.items()):key.value=value;key.keyframe_insert('value',frame=f)
  key.value=0
 for fc in trim.data.shape_keys.animation_data.action.fcurves:
  for kp in fc.keyframe_points:kp.interpolation='LINEAR'
  fc.modifiers.new('CYCLES')
horse.animation_data.action=d['walk']
for o in props+[horse]:
 for fc in o.animation_data.action.fcurves:
  if o!=horse:
   for kp in fc.keyframe_points:kp.interpolation='LINEAR'
  if not any(m.type=='CYCLES' for m in fc.modifiers):fc.modifiers.new('CYCLES')
error=0.
guard_checks=[]
for phase in range(33):
 scene.frame_set(phase);bpy.context.view_layer.update()
 guard_checks.append(d['safe_pose'].require_safe(rig,d['setup']))
 for o in [rig,horse]:
  for name,m in expected[phase][o.name].items():
   now=o.matrix_world@o.pose.bones[name].matrix
   error=max(error,max(abs(now[i][j]-m[i][j]) for i in range(4) for j in range(4)))
# Re-keying native float32 transform channels introduced a measured 3.8e-6
# world-matrix rounding difference. Keep a tight 5e-6 numeric tolerance; the
# original anatomical guard above is unchanged and independently mandatory.
assert error<5e-6,('Animated assembly changed protected pose',error)
scene.render.fps=40;scene.frame_start=0;scene.frame_end=31;scene.frame_set(0)
ns['gk'].aim_camera(ns['cam'],ns['Vector']((0,-.02,1.28)),(-.72,.7,-.24),3.45);scene.camera=ns['cam']
bpy.context.preferences.filepaths.save_version=0
path=W/'Cataphract_Canter_Armor_R53_Preview.blend';bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
(H/'preview_scene.json').write_text(json.dumps({'scene':str(path),'sha256':c.sha(path),'status':'PROPOSED; actual cached-physics animated assembly, not a game install','fps':40,'frame_start':0,'frame_end':31,'maximum_world_pose_error':error,'world_matrix_float32_tolerance':5e-6,'native_guard_checks':guard_checks,'native_rotation_modes_preserved':True,'physics_cache':str(ns['cache_path'])},indent=2))
print('## actual animated assembly',str(path),'pose error',error,flush=True)
