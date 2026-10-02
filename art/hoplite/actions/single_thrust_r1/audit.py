"""Fresh-reopen preservation and sampled continuity/contact audit; not anatomical certification."""
import bpy,sys,json,hashlib,math
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE.parent));sys.dont_write_bytecode=True
import b1_common as b1,b2_common as b2,b3_common
from b3_melee import face_clearance
BASE=HERE.parents[1]/'buckle_metal_candidate/hoplite_buckle_metal.blend'
ns={'__file__':str(HERE.parent/'death_physics_r4/material_audit.py')};exec(compile((HERE.parent/'death_physics_r4/material_audit.py').read_text(encoding='utf-8').split('record=json.loads')[0],'<material helper>','exec'),ns)
def digest(d):return hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
def protected():
 rig=bpy.data.objects[b1.RIG]
 meshes={o.name:digest({'verts':[list(v.co) for v in o.data.vertices],'polys':[list(p.vertices) for p in o.data.polygons],
  'uv':[[list(u.uv) for u in layer.data] for layer in o.data.uv_layers],
  'weights':[[(g.group,g.weight) for g in v.groups] for v in o.data.vertices],
  'slots':[s.material.name if s.material else None for s in o.material_slots]}) for o in bpy.data.objects if o.type=='MESH'}
 materials={m.name:ns['hash_material'](m) for m in bpy.data.materials}
 bones={b.name:[list(row) for row in b.matrix_local] for b in rig.data.bones}
 fingers={n:list(rig.pose.bones[n].rotation_quaternion) for n in b1.FINGERS}
 scales={o.name:list(o.scale) for o in bpy.data.objects};scales.update({'bone:'+b.name:list(b.scale) for b in rig.pose.bones})
 actions={a.name:digest([(f.data_path,f.array_index,[(list(k.co),k.interpolation) for k in f.keyframe_points]) for f in a.fcurves]) for a in bpy.data.actions}
 return dict(meshes=meshes,materials=materials,rest_bones=bones,fingers=fingers,scales=scales,actions=actions)
bpy.ops.wm.open_mainfile(filepath=str(BASE));original=protected()
bpy.ops.wm.open_mainfile(filepath=str(HERE/'out/hoplite_single_thrust.blend'));saved=protected()
assert bpy.context.scene.render.fps==40 and bpy.context.scene.render.fps_base==1.0
checks={k:original[k]==saved[k] for k in original if k!='actions'}
scale_delta={n:max(abs(a-b) for a,b in zip(v,saved['scales'][n])) for n,v in original['scales'].items()}
checks['scales']=max(scale_delta.values())<1e-6
print('SCALE_DIFF',[(n,original['scales'][n],saved['scales'][n],d) for n,d in scale_delta.items() if d>=1e-6],flush=True)
checks['original_actions']=all(saved['actions'].get(n)==v for n,v in original['actions'].items())
assert all(checks.values()),checks
ctx=b1.Ctx();ctx.detach();ctx.turntable.animation_data_clear();ctx.turntable.rotation_euler.z=0;bpy.context.view_layer.update()
ctx.grip_height=b2.GRIP_HEIGHT
masks=b2.arm_masks(ctx);assert all(sum(v)>0 for v in masks.values())
tiplocal=max(ctx.props[b2.SPEAR].data.vertices,key=lambda v:v.co.z).co.copy()
results={}
for pitch in ('Level','Up','Down'):
 a=bpy.data.actions['Hoplite_Single_Thrust_'+pitch+'_R1'];ctx.rig.animation_data.action=a
 rows=[];previous=None;initial=None
 for i in range(133):
  t=i/2;ctx.scene.frame_set(int(t),subframe=t-int(t));bpy.context.view_layer.update()
  pose=b1.capture(ctx.rig);ankles={s:ctx.rig.matrix_world@ctx.rig.pose.bones['foot_'+s].head for s in 'lr'}
  tip=ctx.props[b2.SPEAR].matrix_world@tiplocal
  if initial is None:initial={'pose':pose,'ankles':ankles,'tip':tip}
  row={'tick':t,'right_wrist_swing_deg':b2.wrist_bend(ctx),'left_bind_relative_wrist_deg':b2.wrist_bend(ctx,'l'),
   'knuckle_to_shaft_deg':b2.knuckle_angle(ctx,ctx.props[b2.SPEAR].matrix_world),
   'ankle_drift_mm':max((ankles[s]-initial['ankles'][s]).length*1000 for s in 'lr'),
   'sole_ground_mm':[1000*(b1.sole_min(ctx,s)-b1.GROUND_Z) for s in 'lr'],
   'tip_world_m':list(tip)}
  if previous:
   row['max_local_bone_step_deg']=max(math.degrees(previous['pose'][n][0].rotation_difference(pose[n][0]).angle) for n in b1.BODY)
   row['tip_step_mm']=(tip-previous['tip']).length*1000
  if i%2==0:
   row['contacts']=b2.prop_overlaps(ctx,pose,masks);row['head_clearance']=face_clearance(ctx,pose)
   ctx.rig.animation_data.action=a
  rows.append(row);previous={'pose':pose,'tip':tip}
 loop=max(math.degrees(initial['pose'][n][0].rotation_difference(pose[n][0]).angle) for n in b1.BODY)
 component_error=max(abs(a-b) for n in b1.BODY for a,b in zip(initial['pose'][n][0],pose[n][0]))
 results[pitch.lower()]={'samples':133,'contact_samples':67,'loop_error_deg':loop,
  'loop_max_quaternion_component_error':component_error,
  'max_ankle_drift_mm':max(r['ankle_drift_mm'] for r in rows),
  'max_right_wrist_swing_deg':max(r['right_wrist_swing_deg'] for r in rows),
  'max_knuckle_to_shaft_deg':max(r['knuckle_to_shaft_deg'] for r in rows),
  'max_half_tick_bone_step_deg':max(r.get('max_local_bone_step_deg',0) for r in rows),
  'max_half_tick_tip_step_mm':max(r.get('tip_step_mm',0) for r in rows),
  'max_contacts':{k:max(r['contacts'][k] for r in rows if 'contacts' in r) for k in ('spear_body','spear_shield','shield_body')},
  'min_face_clearance_mm':min(r['head_clearance']['face_mm'] for r in rows if 'head_clearance' in r),
  'rows':rows}
 print('AUDIT',pitch,{k:v for k,v in results[pitch.lower()].items() if k!='rows'},flush=True)
 ctx.detach()
report={'protected':checks,'max_scale_delta':max(scale_delta.values()),'scale_tolerance':1e-6,'counts':{k:len(v) for k,v in original.items()},'arm_selection_vertices':{k:int(sum(v)) for k,v in masks.items()},
 'motions':results,'coverage':'399 half-tick pose samples, 201 discrete triangle-contact samples; sampled checks, not swept collision or complete anatomical certification. Own grip/strap contacts separately reported. Human review pending.'}
(HERE/'audit.json').write_text(json.dumps(report,indent=1)+'\n',encoding='utf-8')
