"""Verify real rig, skinning, closed grasp and default legs over the full walk."""
import bpy,json,sys,hashlib,math
from pathlib import Path
import numpy as np
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/reference_workflow/checks'),str(repo/'art/lord/animation_review/motion_safety_r16')]
import gear_kit as gk,compare_preservation as cp
from guard import constraints,matrix_values
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False);candidate=Path(bpy.data.filepath);source=Path('C:/CodexArtBackups/lord-varangian/shoulder_r24/layers_v1/B_native_continuous_sleeves.blend');arm_report=json.loads(Path('C:/CodexArtBackups/lord-varangian/shoulder_legs_r25/arm_v1/report.json').read_text());assert cp.sha_file(candidate)==arm_report['candidate_sha256'];assert cp.sha_file(source)=='bc52e5044eeb2b940959f83692e13f88117cc35df4c81bb6bd96e66a819e9256';grasp=arm_report['protected_grasp_vertices'];cloth=set(arm_report['cloth_vertices'])
def capture():
 actions={}
 for a in bpy.data.actions:
  h=hashlib.sha256()
  for fc in cp.action_curves(a):
   h.update((fc.data_path+':'+str(fc.array_index)).encode())
   for prop in ['co','handle_left','handle_right']:
    v=np.empty(len(fc.keyframe_points)*2);fc.keyframe_points.foreach_get(prop,v);h.update(v.tobytes())
   h.update(str([k.interpolation for k in fc.keyframe_points]).encode())
  actions[a.name]=h.hexdigest()
 raw={}
 for o in bpy.data.objects:
  if o.type!='MESH':continue
  h=hashlib.sha256();v=np.empty(len(o.data.vertices)*3);o.data.vertices.foreach_get('co',v);h.update(v.tobytes());loop=np.empty(len(o.data.loops),dtype=np.int32);o.data.loops.foreach_get('vertex_index',loop);h.update(loop.tobytes())
  for uv in o.data.uv_layers:
   a=np.empty(len(uv.data)*2);uv.data.foreach_get('uv',a);h.update(a.tobytes())
  groups={g.index:g.name for g in o.vertex_groups};weights=cp.digest([[(groups[g.group],g.weight) for g in v.groups if groups[g.group]!='Lord_R25_Cloth_Only_Volume'] for v in o.data.vertices]);raw[o.name]=dict(geometry_uv=h.hexdigest(),weights=weights)
 rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];return dict(actions=actions,raw=raw,rests={b.name:matrix_values(b.matrix_local) for b in rig.data.bones},constraints={p.name:constraints(p) for p in rig.pose.bones},active=rig.animation_data.action.name)
def sample():
 rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];arm=bpy.data.objects['Male_Peasant_Arms'];mask=next(m for m in arm.modifiers if m.type=='MASK');mask.show_viewport=False;bpy.context.view_layer.update();rows=[]
 faces=np.asarray([tuple(p.vertices) for p in arm.data.polygons if len(p.vertices)==3 and all(i in cloth for i in p.vertices)],dtype=int);rest=np.asarray([tuple(v.co) for v in arm.data.vertices]);rest_area=np.linalg.norm(np.cross(rest[faces[:,1]]-rest[faces[:,0]],rest[faces[:,2]]-rest[faces[:,0]]),axis=1);keep=rest_area>1e-10;faces=faces[keep];rest_area=rest_area[keep];assert len(faces)>200
 for i in range(241):
  f=240+i*.5;bpy.context.scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update();v,t=gk.world_mesh(arm);assert len(v)==len(arm.data.vertices);area=np.linalg.norm(np.cross(v[faces[:,1]]-v[faces[:,0]],v[faces[:,2]]-v[faces[:,0]]),axis=1)/rest_area
  elbow={};scale=0;native_errors=[]
  for p in rig.pose.bones:
   if p.name.startswith(('upperarm_','lowerarm_','VG_ANAT_ARM_')):scale=max(scale,float(np.abs(np.asarray(p.matrix.to_scale())-1).max()))
   if p.name.startswith('VG_ANAT_ARM_'):
    for c in p.constraints:
     if c.type=='LIMIT_ROTATION' and not c.mute:
      for j,a in enumerate('xyz'):
       if getattr(c,'use_limit_'+a) and not getattr(c,'min_'+a)-1e-6<=p.rotation_euler[j]<=getattr(c,'max_'+a)+1e-6:native_errors.append(p.name)
  for side in ['l','r']:
   upper=rig.pose.bones['upperarm_'+side];lower=rig.pose.bones['lowerarm_'+side];elbow[side]=math.degrees((upper.tail-upper.head).angle(lower.tail-lower.head));assert 5<=elbow[side]<=130
  assert scale<1e-5 and not native_errors
  leg=bpy.data.objects['Male_Peasant_Legs'].evaluated_get(bpy.context.evaluated_depsgraph_get());m=leg.to_mesh();leg_state=cp.digest([len(m.vertices),len(m.polygons),[p.material_index for p in m.polygons]]);leg.to_mesh_clear()
  rows.append(dict(frame=f,bones=cp.digest([(p.name,matrix_values(p.matrix),matrix_values(p.matrix_basis)) for p in rig.pose.bones]),grasp=v[grasp].copy(),mace=cp.digest(gk.world_mesh(bpy.data.objects['Lord_Mace'])[0].tolist()),minimum_arm_cloth_area_ratio=float(area.min()),cloth_below_10pct_area=int((area<.1).sum()),elbow_flex_deg=elbow,maximum_scale_error=scale,leg_state=leg_state))
  if i%60==0:print('## R25 rig/deformation audit',bpy.data.filepath,f,flush=True)
 mask.show_viewport=True;return rows
ca=capture();cs=sample();bpy.ops.wm.open_mainfile(filepath=str(source));sa=capture();ss=sample();assert ca==sa, 'Raw source geometry/UV/deform weights/rest/constraints/actions changed'
grip_error=0
for a,b in zip(cs,ss):
 assert a['bones']==b['bones'] and a['mace']==b['mace'] and a['leg_state']==b['leg_state'];grip_error=max(grip_error,float(np.linalg.norm(a['grasp']-b['grasp'],axis=1).max()))
assert grip_error<1e-7;assert len({r['leg_state'] for r in cs})==1
summary=lambda rows:dict(minimum_cloth_area_ratio=min(r['minimum_arm_cloth_area_ratio'] for r in rows),worst_faces_below_10pct=max(r['cloth_below_10pct_area'] for r in rows),maximum_scale_error=max(r['maximum_scale_error'] for r in rows),elbow_flex_ranges={side:[min(r['elbow_flex_deg'][side] for r in rows),max(r['elbow_flex_deg'][side] for r in rows)] for side in ['l','r']})
report=dict(status='PASS scoped rig and protected grasp; author deformation review pending',source=str(source),source_sha256=cp.sha_file(source),candidate=str(candidate),candidate_sha256=cp.sha_file(candidate),half_native_samples=241,actions_preserved=len(sa['actions']),all_bones_exact=True,raw_geometry_uv_deform_weights_preserved=True,grasp_error_m=grip_error,mace_exact=True,leg_topology_material_indices_constant=True,source_deformation=summary(ss),candidate_deformation=summary(cs),limits=['Full equipped walking action only. Constraints cannot certify all anatomy; all-angle visual review required.','Area ratios measure local surface compression, not biological tissue or complete garment clearance.','Default shader restoration and cloth visibility are authorized exceptions; no pose/geometry changes.'])
(out/'audit.json').write_text(json.dumps(report,indent=2));print('## R25 protected actor audit',json.dumps(report),flush=True)
