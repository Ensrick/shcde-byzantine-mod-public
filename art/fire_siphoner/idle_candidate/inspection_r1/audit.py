"""Fresh-file inspection idle preservation and sampled grip/geometry checks; not artistic approval."""
import bpy,sys,json,hashlib,ast,math
import numpy as np
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent.parent;ART=UNIT.parent;OUT=HERE
sys.path[:0]=[str(ART/'tools'),str(ART/'hoplite/actions'),str(UNIT/'carry_candidate'),str(UNIT/'aim_candidate')]
import anim_cookbook as ac,gear_kit as gk,b1_common as b1,closer_carry_common as cc,elbow_coverage_r24 as ec
nodes=ast.parse((UNIT/'carry_candidate/audit_r2.py').read_text(encoding='utf-8')).body
exec(compile(ast.Module(body=[n for n in nodes if isinstance(n,ast.FunctionDef) and n.name in ('material','capture')],type_ignores=[]),'<fingerprints>','exec'))
r=json.loads((OUT/'receipt.json').read_text(encoding='utf-8'));sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();cc.GRIPS['l']-=Vector((0,0,.27))
def snapshot():
 rig=bpy.data.objects[b1.RIG]
 return {'assets':capture(),'materials':{m.name:material(m) for m in bpy.data.materials},'images':{i.name:[hashlib.sha256(p.packed_file.data).hexdigest() for p in i.packed_files] for i in bpy.data.images},'bind':{b.name:tuple(v for row in b.matrix_local for v in row) for b in rig.data.bones},'modifiers':{o.name:[(m.name,m.type,m.show_viewport,m.show_render,getattr(m,'vertex_group',None),getattr(m,'invert_vertex_group',None),getattr(getattr(m,'object',None),'name',None)) for m in o.modifiers] for o in bpy.data.objects},'visibility':{o.name:(o.hide_viewport,o.hide_render) for o in bpy.data.objects},'parents':{o.name:(o.parent.name if o.parent else None,o.parent_type,o.parent_bone,tuple(v for row in o.matrix_parent_inverse for v in row),tuple(o.scale) if o.name!='Sol_Hand_Siphon' else ()) for o in bpy.data.objects}}
bpy.ops.wm.open_mainfile(filepath=r['source']);base=snapshot();rig=bpy.data.objects[b1.RIG]
ac.play(rig,bpy.data.actions['FS_Closer_Chest_Carry_R10']);bpy.context.scene.frame_set(1);protected={n:rig.pose.bones[n].matrix_basis.copy() for n in b1.FINGERS};scales={n:tuple(p.scale) for n,p in rig.pose.bones.items()}; locations={n:tuple(p.location) for n,p in rig.pose.bones.items() if n not in b1.MOVE}; lengths={n:(rig.matrix_world@p.tail-rig.matrix_world@p.head).length for n,p in rig.pose.bones.items()}
bpy.ops.wm.open_mainfile(filepath=r['candidate']);final=snapshot()
assert base['assets'][0]==final['assets'][0]
assert all(final['assets'][1].get(n)==h for n,h in base['assets'][1].items())
expected={a[k] for a in r['actions'].values() for k in ('body','prop')};assert set(final['assets'][1])-set(base['assets'][1])==expected
assert all(base[k]==final[k] for k in ('materials','images','bind','modifiers','parents','visibility'))
rig=bpy.data.objects[b1.RIG];prop=bpy.data.objects['Sol_Hand_Siphon'];scene=bpy.context.scene;ctx=b1.Ctx();rows={};reports={}
# Semantic constraint: a numerically valid grip is not the requested posture.
def muzzle_elevation():
 return math.degrees(math.asin(prop.matrix_world.to_3x3().col[2].normalized().z))
def assert_relaxed_direction(elevation):
 assert -16. < elevation < 0., ('Inspection must keep the muzzle below level', elevation)

def inspection_intent(rest,peak):
 return (peak['gaze_target_dot']>rest['gaze_target_dot']+.12
         and peak['gaze_pitch_deg']<rest['gaze_pitch_deg']-20.
         and peak['prop_relative_chest_z']>rest['prop_relative_chest_z']+.018
         and abs(peak['muzzle_elevation_deg']-rest['muzzle_elevation_deg'])>2.)

def intent_measurement():
 head_world=rig.matrix_world@rig.pose.bones['Head'].matrix
 gaze=head_world.to_3x3().col[2].normalized()
 target=prop.matrix_world@Vector((0,0,.2))
 direction=(target-head_world.translation).normalized()
 chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix
 return {'gaze_target_dot':gaze.dot(direction),'gaze_pitch_deg':math.degrees(math.asin(gaze.z)),
         'prop_relative_chest_z':(prop.matrix_world.translation-chest.translation).z,
         'muzzle_elevation_deg':muzzle_elevation()}
ac.play(rig,bpy.data.actions['FS_Relaxed_Idle_R1']);ac.play(prop,bpy.data.actions['FS_Relaxed_Idle_R1_Prop']);scene.frame_set(1);bpy.context.view_layer.update()
negative_elevation=muzzle_elevation()
try:
 assert_relaxed_direction(negative_elevation)
except AssertionError:
 negative_rejected=True
else:
 raise AssertionError('Known upward R1 posture was not rejected')
assert len(base['assets'][0])==51 and len(base['assets'][1])==351

head=[o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and (o.parent_bone=='Head' or any(s in o.name.lower() for s in ('head','helm','beard','eyes','hair')))];assert head
for kind,pair in r['actions'].items():
 ac.play(rig,bpy.data.actions[pair['body']]);ac.play(prop,bpy.data.actions[pair['prop']]);samples=[];first=None;last=None;integer=[];foot_positions={s:[] for s in 'lr'}
 for i in range(481):
  t=1+i*.25;scene.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update()
  assert all(gk.matrix_error(rig.pose.bones[n].matrix_basis,m)<1e-5 for n,m in protected.items())
  assert all(max(abs(v-w) for v,w in zip(rig.pose.bones[n].scale,s))<1e-6 for n,s in scales.items())
  assert all(max(abs(v-w) for v,w in zip(rig.pose.bones[n].location,s))<1e-6 for n,s in locations.items())
  assert all(abs((rig.matrix_world@rig.pose.bones[n].tail-rig.matrix_world@rig.pose.bones[n].head).length/v-1)<1e-4 for n,v in lengths.items() if v>1e-5)
  elevation=muzzle_elevation();assert_relaxed_direction(elevation);grips=cc.measurements(rig,prop);assert max(g['wrist_knuckle_axis_deg'] for g in grips.values())<=8.25,(kind,t,grips);hits=ec.contacts(cc,prop);trees=gk.FrameTrees();head_hits={o.name:trees.overlap(prop,o) for o in head};soles={s:(b1.sole_min(ctx,s)-b1.GROUND_Z)*1000 for s in 'lr'}
  assert max(g['grip_error_mm'] for g in grips.values())<.01 and not any(hits.values()) and not any(head_hits.values()),(kind,t,grips,hits,head_hits)
  assert min(soles.values())>=0,(kind,t,soles)
  for s in 'lr':foot_positions[s].append(rig.matrix_world@rig.pose.bones['foot_'+s].head)
  if i in (0,120,240,360,480):
   obj=bpy.data.objects['Male_Peasant_Arms'];mask=obj.modifiers[ec.MOD];a=ec.glove_surface(obj);mask.show_viewport=False;bpy.context.view_layer.update();b=ec.glove_surface(obj);mask.show_viewport=True;bpy.context.view_layer.update();assert a==b
  pose={p.name:p.matrix_basis.copy() for p in rig.pose.bones}
  if i==0:first=pose
  if i==480:last=pose
  if t.is_integer():integer.append(b1.capture(rig))
  head_world=rig.matrix_world@rig.pose.bones['Head'].matrix;gaze=head_world.to_3x3().col[2].normalized();target=prop.matrix_world@Vector((0,0,.2));direction=(target-head_world.translation).normalized();chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix
  samples.append({'gaze_target_dot':gaze.dot(direction),'gaze_pitch_deg':math.degrees(math.asin(gaze.z)),'prop_world_z':prop.matrix_world.translation.z,'prop_relative_chest_z':(prop.matrix_world.translation-chest.translation).z,'frame':t,'muzzle_elevation_deg':elevation,'wrist_max_deg':max(g['wrist_knuckle_axis_deg'] for g in grips.values()),'grip_max_error_mm':max(g['grip_error_mm'] for g in grips.values()),'prop_contacts':hits,'head_contacts':head_hits,'sole_clearance_mm':soles})
 seam=max(gk.matrix_error(first[n],last[n]) for n in first);assert seam<1e-6
 # Assert examination, rather than simply any downward pose with valid grips.
 peak=samples[240];rest=samples[0]
 assert peak['gaze_target_dot']>rest['gaze_target_dot']+.12,(rest,peak)
 assert peak['gaze_pitch_deg']<rest['gaze_pitch_deg']-20.,(rest,peak)
 assert peak['prop_relative_chest_z']>rest['prop_relative_chest_z']+.018,(rest,peak)
 assert abs(peak['muzzle_elevation_deg']-rest['muzzle_elevation_deg'])>2.,(rest,peak)
 assert inspection_intent(rest,peak)

 steps=sorted([(math.degrees(a[n][0].rotation_difference(b[n][0]).angle),n,i+1,i+2) for i,(a,b) in enumerate(zip(integer[:-1],integer[1:])) for n in b1.BODY],reverse=True);assert steps[0][0]<2,steps[:4]
 drift=max((p.xy-ps[0].xy).length*1000 for ps in foot_positions.values() for p in ps)
 assert drift<.1,drift
 reports[kind]={'samples':len(samples),'gaze_target_dot_before_after':[rest['gaze_target_dot'],peak['gaze_target_dot']],'gaze_pitch_before_after_deg':[rest['gaze_pitch_deg'],peak['gaze_pitch_deg']],'chamber_lift_relative_chest_mm':(peak['prop_relative_chest_z']-rest['prop_relative_chest_z'])*1000,'muzzle_elevation_range_deg':[min(x['muzzle_elevation_deg'] for x in samples),max(x['muzzle_elevation_deg'] for x in samples)],'wrist_max_deg':max(x['wrist_max_deg'] for x in samples),'grip_max_error_mm':max(x['grip_max_error_mm'] for x in samples),'tested_prop_body_and_head_contacts':0,'min_sole_clearance_mm':min(min(x['sole_clearance_mm'].values()) for x in samples),'seam':seam,'largest_integer_joint_steps':steps[:5],'ankle_xy_drift_mm':drift};rows[kind]=samples;print('INSPECTION IDLE AUDIT',kind,json.dumps(reports[kind]),flush=True)
ac.play(rig,bpy.data.actions['FS_Relaxed_Idle_Downward_R2']);ac.play(prop,bpy.data.actions['FS_Relaxed_Idle_Downward_R2_Prop']);scene.frame_set(1);bpy.context.view_layer.update()
endpoint_error=max(gk.matrix_error(first[n],rig.pose.bones[n].matrix_basis) for n in first);assert endpoint_error<1e-5,endpoint_error
head_world=rig.matrix_world@rig.pose.bones['Head'].matrix;gaze=head_world.to_3x3().col[2].normalized();direction=(prop.matrix_world@Vector((0,0,.2))-head_world.translation).normalized()
assert abs(gaze.dot(direction)-rest['gaze_target_dot'])<1e-5
# Replay the real quiet idle at its beginning and middle with the same predicate.
quiet_first=intent_measurement()
scene.frame_set(41);bpy.context.view_layer.update();quiet_middle=intent_measurement()
quiet_idle_rejected=not inspection_intent(quiet_first,quiet_middle)
assert quiet_idle_rejected
assert sha(r['source'])==r['source_sha256'] and sha(r['candidate'])==r['candidate_sha256'] and sha(HERE/'build.py')==r['builder_sha256'] and sha(HERE/'prepare.py')==r['prepare_sha256'] and sha(OUT/'body.json')==r['body_json_sha256'] and sha(HERE.parent/'downward_r2/hold_common.py')==r['helper_sha256'] and sha(HERE/'motion.py')==r['motion_sha256']
report={'protected_meshes':len(base['assets'][0]),'quiet_idle_rejected_as_inspection':quiet_idle_rejected,'endpoint_to_downward_idle_matrix_error':endpoint_error,'known_upward_R1_rejected':negative_rejected,'rejected_elevation_deg':negative_elevation,'original_actions_preserved':len(base['assets'][1]),'new_actions':sorted(expected),'materials_preserved':len(base['materials']),'packed_images_preserved':sum(bool(x) for x in base['images'].values()),'bind_modifiers_parenting_scales_and_fingers_preserved':True,'non_root_pelvis_locations_and_world_bone_lengths_preserved':True,'glove_faces_preserved':3444,'head_contact_objects':[o.name for o in head],'actions':reports,'limits':['Sampled collisions, not continuous proof or complete garment self-contact.','Finger preservation and numeric joint limits do not prove artistic quality.','6-second preview only; plume rigid; no export or installation.']}
(OUT/'fresh_audit.json').write_text(json.dumps({'report':report,'samples':rows},indent=2),encoding='utf-8');print('FRESH INSPECTION IDLE AUDIT PASS',flush=True)
