"""Bounded additive rigid Z support for the whole matching scabbard assembly."""
from pathlib import Path
import sys,json,hashlib
import bpy,numpy as np
from mathutils import Vector,Matrix
import math
H=Path(__file__).resolve().parent;S=json.loads((H/'scene_receipt.json').read_text());O=Path(S['scene']).parent
sys.path.insert(0,str(H.parent/'design_r67'));import bulk_surface
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(S['scene'])==S['sha256'];bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene
names=['Mameluke_Sabre_Roll_Corrected_R10','Mameluke_R38_Matching_Sabre_Scabbard','Mameluke_R38_Scabbard_Suspension_Ring_1','Mameluke_R38_Scabbard_Suspension_Ring_2','Mameluke_R38_Kit_Suspension_1']
parts=[bpy.data.objects[n] for n in names];s.frame_set(1);bpy.context.view_layer.update();local={};proof=[]
for o in parts:
 v,t=bulk_surface.surface(o);v=v[np.unique(t)];m=np.array(o.matrix_world.inverted());local[o.name]=(np.column_stack([v,np.ones(len(v))])@m.T)[:,:3]
def cached(o):
 m=np.array(o.matrix_world);return local[o.name]@m[:3,:3].T+m[:3,3]
for f in [1,7,8,14,32.5,40.5,73,193,233]:
 s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
 for o in parts:
  v,t=bulk_surface.surface(o);error=float(np.abs(v[np.unique(t)]-cached(o)).max());assert error<3e-6,(f,o.name,error)
  proof.append({'phase':f,'object':o.name,'actual_native_cache_error_m':error})
# Modifier suppression is calculation-only after native local geometry proof;
# original armature pose must remain identical and all flags restored before save.
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];pose=np.array([rig.matrix_world@b.matrix for b in rig.pose.bones])
flags=[(m,m.show_viewport) for o in s.objects if o.type=='MESH' for m in o.modifiers]
for m,flag in flags:m.show_viewport=False
bpy.context.view_layer.update();assert np.abs(pose-np.array([rig.matrix_world@b.matrix for b in rig.pose.bones])).max()<2e-6
rows=[];tracks={n:[] for n in names}
for k in range(465):
 f=1+k/2;s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();z=min(float(cached(o)[:,2].min()) for o in parts)
 original={o.name:o.matrix_world.copy() for o in parts};points={o.name:cached(o) for o in parts}
 case=points[names[1]];pivot=case[np.argmin(case[:,2])]
 hilt=points[names[0]];lowest=hilt[np.argmin(hilt[:,2])];r=lowest-pivot
 axis=np.array([r[1],-r[0],0.]);axis=axis/max(np.linalg.norm(axis),1e-12)
 chosen=None
 for degrees in np.arange(0,6.01,.5):
  rot=Matrix.Rotation(math.radians(float(degrees)),4,Vector(axis)) if degrees else Matrix.Identity(4)
  transform=Matrix.Translation(Vector(pivot))@rot@Matrix.Translation(-Vector(pivot))
  m=np.array(transform);minimum=min(float((v@m[:3,:3].T+m[:3,3])[:,2].min()) for v in points.values());lift=max(0,.004-minimum)
  if lift<=.030:
   transform.translation.z+=lift;chosen=(transform,float(degrees),lift);break
 if chosen is None:
  (H/'floor_fit_failure.json').write_text(json.dumps({'frame':f,'minimum_before_m':z,'hilt_lowest':lowest.tolist(),'pivot':pivot.tolist(),'axis':axis.tolist(),'guard':'No support under6degrees/30mm'},indent=2))
  raise AssertionError(('No bounded rigid ground fit',f,z))
 transform,degrees,lift=chosen
 for n in names:tracks[n].append(transform@original[n])
 rows.append({'frame':f,'minimum_before_m':z,'lift_m':lift,'rotation_deg':degrees,'pivot':pivot.tolist(),'axis':axis.tolist()})
maximum=max(r['lift_m'] for r in rows);assert maximum<=.030
for m,flag in flags:m.show_viewport=flag
for o in parts:
 o.animation_data_clear();o.parent=None;o.parent_bone='';o.rotation_mode='QUATERNION';prev=None
 for i,m in enumerate(tracks[o.name]):
  o.matrix_world=m
  if prev:o.rotation_quaternion.make_compatible(prev)
  prev=o.rotation_quaternion.copy()
  for prop in ['location','rotation_quaternion','scale']:o.keyframe_insert(prop,frame=1+i/2)
 for fc in o.animation_data.action.fcurves:
  for key in fc.keyframe_points:key.interpolation='LINEAR'
s.frame_set(1);bpy.context.view_layer.update();out=O/'Mameluke_R72_Ordinary_Lance_Death_Dense_Grip_Floor_Review.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
(H/'scene_receipt_before_floor_fit.json').write_text(json.dumps(S,indent=2),encoding='utf-8')
S.update(scene=str(out),sha256=sha(out),floor_fit={'objects':names,'maximum_lift_m':maximum,'maximum_rotation_deg':max(r['rotation_deg'] for r in rows),
 'scope':'Uniform rigid whole-assembly support: at most6degrees around original case floor support and30mm Z, original relative kit mount/raw meshes/materials unchanged. Native parents replaced by465 half-phase rigid world keys. Original body/horse/shield/blood unchanged.',
 'native_cache_proof':proof,'samples':rows})
S['allowed_changes']+=' Bounded rigid whole-scabbard/saber/strap ground support after fall, declared in floor_fit; release8 before rapid arm fall at14. Dense quarter-key actual palm attachment1..7;7..8 is release interpolation.'
(H/'scene_receipt.json').write_text(json.dumps(S,indent=2),encoding='utf-8');print('## whole stowed kit rigid floor support',maximum,flush=True)
