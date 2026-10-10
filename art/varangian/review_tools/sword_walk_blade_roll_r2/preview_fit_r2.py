"""One equipped walk pose: axial sword roll, same proposed shield carry."""
import bpy,sys,json,math,hashlib,importlib.util
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;OUT=ROOT/'art/varangian/review/sword_walk_blade_roll_r2/fitted_r2'
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def mesh(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@p.co for p in m.vertices];t=[tuple(p.vertices) for p in m.loop_triangles];e.to_mesh_clear();assert v and t;return v,t
def contacts(w):
 v,t=mesh(w);tree=BVHTree.FromPolygons(v,t,all_triangles=True);result={};classified=[]
 w.data.calc_loop_triangles()
 for n in ['Varangian_Armour_Torso','Varangian_Armour_BG','Male_Peasant_Arms','CC0_Head_Only','Varangian_Core_sword_shield_Shield']:
  obj=bpy.data.objects[n];a,b=mesh(obj);pairs=tree.overlap(BVHTree.FromPolygons(a,b,all_triangles=True));result[n]=len(pairs)
  if n=='Male_Peasant_Arms':
   e=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();group_names={g.index:g.name for g in obj.vertex_groups}
   for i,j in pairs:
    tri=w.data.loop_triangles[i];material=w.data.materials[tri.material_index].name;zs=[w.data.vertices[k].co.z for k in tri.vertices]
    weights=[]
    for k in m.loop_triangles[j].vertices:
     weights.append(sum(g.weight for g in m.vertices[k].groups if group_names[g.group]=='hand_r' or (group_names[g.group].endswith('_r') and group_names[g.group].startswith(('index','middle','ring','pinky','thumb')))))
    part='handle' if material=='varangian_sword_grip' and min(zs)>=-.055 and max(zs)<=.049 else 'pommel_rim' if material=='varangian_sword_gold_restored' and min(zs)>=-.055 and max(zs)<-.045 else 'non_grip'
    intentional=(part=='handle' and min(weights)>=.95) or (part=='pommel_rim' and min(weights)>=.94)
    classified.append({'weapon_triangle':i,'arm_triangle':j,'part':part,'material':material,'weapon_local_z':[min(zs),max(zs)],'right_hand_finger_weights':weights,'intentional_closed_grip':intentional})
   e.to_mesh_clear()
 return result,min(p.z for p in v),{'pairs':classified,'intentional_handle_pairs':sum(p['intentional_closed_grip'] and p['part']=='handle' for p in classified),'intentional_pommel_rim_pairs':sum(p['intentional_closed_grip'] and p['part']=='pommel_rim' for p in classified),'unexpected_pairs':sum(not p['intentional_closed_grip'] for p in classified)}
source=ROOT/'art/varangian/review/onehand_walk_r2/Varangian_OneHand_Walk_R2_sword.blend';source_sha='300906a0923ebd5f13c51bfb8727ef399c69c87ede2657a16c107fbbc08c96b3'
prior=ROOT/'art/varangian/review/onehand_shield_tilt_r2/report.json';report=json.loads(prior.read_text(encoding='utf-8'))
assert sha(source)==source_sha;assert not (OUT/'report.json').exists();OUT.mkdir(exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);sc=bpy.context.scene;sc.frame_set(15)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0;bpy.context.view_layer.update()
original_pose={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
source_action=rig.animation_data.action;assert not rig.animation_data.drivers
rig.animation_data.action=None
for n,m in original_pose.items():rig.pose.bones[n].matrix_basis=m
bpy.context.view_layer.update()
assert max(abs(x-y) for n,m in original_pose.items() for a,b in zip(m,rig.pose.bones[n].matrix_basis) for x,y in zip(a,b))<1e-6
shield=bpy.data.objects['Varangian_Core_sword_shield_Shield'];sword=bpy.data.objects['Varangian_Core_sword_shield_Weapon']
upper=rig.pose.bones['upperarm_l'];m=upper.matrix.copy();pivot=m.translation.copy()
upper.matrix=Matrix.Translation(pivot)@Matrix.Rotation(math.radians(-6),4,'Y')@Matrix.Rotation(math.radians(-10),4,'X')@Matrix.Translation(-pivot)@m
bpy.context.view_layer.update();shield.animation_data_clear();shield.matrix_world=Matrix(report['before_after']['top_out']['matrix']);bpy.context.view_layer.update()
shield_pose=shield.matrix_world.copy();before=sword.matrix_world.copy();coords=np.array([list(v.co) for v in sword.data.vertices]);geometry_sha=hashlib.sha256(coords.tobytes()).hexdigest()
blade=coords[coords[:,2]>.12];_,eig=np.linalg.eigh(np.cov(blade.T));normal=Vector(eig[:,0]);assert abs(normal.x)>.99,'Unexpected blade face axis'
source_normal=(before.to_3x3()@normal).normalized();source_axis=(before.to_3x3()@Vector((0,0,1))).normalized()
baseline,floor0,grip0=contacts(sword)
previous_file=ROOT/'art/varangian/review/sword_walk_blade_roll_r1/r3/report.json';previous_report=json.loads(previous_file.read_text(encoding='utf-8'));previous_matrix=Matrix(previous_report['sword_matrix_after']);previous_top=(previous_matrix.to_3x3()@Vector((0,1,0))).normalized();assert previous_top.z>0
# Transport the complete right arm and sword together; preserve elbow/wrist/fingers.
u=rig.pose.bones['upperarm_r'];upper_before=u.matrix.copy();rig_world=rig.matrix_world.copy();rig_inv=rig_world.inverted();pivot=(rig_world@upper_before).translation.copy()
hand_before=rig_world@rig.pose.bones['hand_r'].matrix;local_roll=Matrix.Rotation(math.radians(60),4,'Z')
sword.animation_data_clear();trials=[]
def arm_pairs():
 obj=bpy.data.objects['Male_Peasant_Arms'];e=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();groups={g.index:g.name for g in obj.vertex_groups};weights=[sum(g.weight for g in p.groups if groups[g.group].endswith('_r')) for p in m.vertices];v=[e.matrix_world@p.co for p in m.vertices];tri=[tuple(p.vertices) for p in m.loop_triangles if max(weights[k] for k in p.vertices)>.5];e.to_mesh_clear();tree=BVHTree.FromPolygons(v,tri,all_triangles=True);counts={}
 for n in ['Varangian_Armour_Torso','Varangian_Armour_BG','Varangian_Core_sword_shield_Shield']:
  a,b=mesh(bpy.data.objects[n]);counts[n]=len(tree.overlap(BVHTree.FromPolygons(a,b,all_triangles=True)))
 return counts
arm_baseline=arm_pairs()
for carry_degrees in [0,.5,1,1.5,2,2.5,3]:
 delta=Matrix.Translation(pivot)@Matrix.Rotation(math.radians(carry_degrees),4,'Y')@Matrix.Translation(-pivot)
 u.matrix=rig_inv@delta@rig_world@upper_before;bpy.context.view_layer.update()
 sword.matrix_world=delta@before@local_roll;bpy.context.view_layer.update()
 counts,minimum,grip=contacts(sword);arm=arm_pairs();ok=all(n==0 for k,n in counts.items() if k!='Male_Peasant_Arms') and minimum>0 and grip['unexpected_pairs']==0 and all(n<=arm_baseline[k] for k,n in arm.items())
 trials.append({'carry_degrees':carry_degrees,'contacts':counts,'arm_contacts':arm,'unexpected_grip_pairs':grip['unexpected_pairs'],'clear':ok,'hand_displacement_m':(rig.pose.bones['hand_r'].matrix.translation-(rig_inv@hand_before).translation).length})
 (OUT/'carry_trials.json').write_text(json.dumps({'baseline_arm_contacts':arm_baseline,'trials':trials},indent=2),encoding='utf-8')
 if ok:break
else:raise AssertionError('No bounded whole-chain clearance fit')
after=sword.matrix_world.copy();hand_after=rig_world@rig.pose.bones['hand_r'].matrix;hand_transport_error=max(abs(x-y) for a,b in zip(hand_after,delta@hand_before) for x,y in zip(a,b));assert hand_transport_error<1e-6
after_normal=(after.to_3x3()@normal).normalized();after_axis=(after.to_3x3()@Vector((0,0,1))).normalized()
result,floor1,grip1=contacts(sword);origin_error=(after.translation-before.translation).length;axis_error=(after_axis-source_axis).length
top=(after.to_3x3()@Vector((0,1,0))).normalized();assert top.z>0 and top.x>previous_top.x,'Upper blade edge did not turn toward body (+X from right-hand carry)'
expected=delta@before@local_roll;assert max(abs(x-y) for a,b in zip(after,expected) for x,y in zip(a,b))<1e-6
relative_roll=previous_matrix.to_3x3().inverted()@(delta.inverted()@after).to_3x3();measured_relative=math.degrees(relative_roll.to_quaternion().angle);assert abs(measured_relative-30)<1e-3
assert abs(after_normal.z)<abs(source_normal.z)/2,'Blade broad face still predominantly up/down'
(OUT/'preflight.json').write_text(json.dumps({'contacts':result,'grip':grip1,'top_edge_before':list(previous_top),'top_edge_after':list(top),'previous_report_sha256':sha(previous_file)},indent=2),encoding='utf-8')
assert all(count==0 for name,count in result.items() if name!='Male_Peasant_Arms') and grip1['unexpected_pairs']==0 and floor1>0,'Unexpected weapon/body or floor contact'
assert hashlib.sha256(np.array([list(v.co) for v in sword.data.vertices]).tobytes()).hexdigest()==geometry_sha
pose_error={n:max(abs(x-y) for a,b in zip(m,rig.pose.bones[n].matrix_basis) for x,y in zip(a,b)) for n,m in original_pose.items() if n not in ('upperarm_l','upperarm_r')}
assert max(pose_error.values())<1e-6,'Unrelated bone/finger pose changed'
state={'state':'PROPOSED_STILL_ONLY','author_review':'pending','source':source.relative_to(ROOT).as_posix(),'source_sha256':source_sha,'prior_shield_report_sha256':sha(prior),'prior_appearance':'sword flat shown outward/upward in shield carry R2; all prior media/reports retained','frame':15,'roll_degrees':60,'relative_to_previous_degrees':-30,'measured_relative_roll_degrees':measured_relative,'clearance_carry_degrees':carry_degrees,'hand_transport_error':hand_transport_error,'right_arm_surface_contacts_before':arm_baseline,'right_arm_surface_contacts_after':arm,'upperarm_r_basis_delta_degrees':math.degrees(original_pose['upperarm_r'].to_quaternion().rotation_difference(u.matrix_basis.to_quaternion()).angle),'sword_matrix_before':[list(x) for x in before],'sword_matrix_after':[list(x) for x in after],'axis_before':list(source_axis),'axis_after':list(after_axis),'broad_face_normal_before':list(source_normal),'broad_face_normal_after':list(after_normal),'origin_error_m':origin_error,'axis_error':axis_error,'source_weapon_geometry_sha256':geometry_sha,'geometry_unchanged':True,'unrelated_bone_basis_max_error':max(pose_error.values()),'source_action_frozen_for_static_pose':source_action.name,'original_finger_pose_unchanged':True,'right_chain_change':'Rigid whole-arm outward shoulder carry adjustment; elbow/wrist/finger relative basis unchanged; no stretch','before_contacts':baseline,'after_contacts':result,'before_grip_classification':{k:v for k,v in grip0.items() if k!='pairs'},'after_grip_classification':{k:v for k,v in grip1.items() if k!='pairs'},'minimum_weapon_z_before_m':floor0,'minimum_weapon_z_after_m':floor1,'limits':['One pose only, no walk-loop authoring or fresh cloak bake.','Axial grip line preserved; not a full palm/handle pressure or clinical anatomy test.','Named mesh triangle contacts do not establish full containment or all-frame clearance.','Proposed shield setting retained; source walk cloak sampled at frame15, no transfer of the later fitted death cloak.','No sprite export/install/game/desktop changes or automatic author approval.']}
(OUT/'contact_classification.json').write_text(json.dumps({'before':grip0,'after':grip1,'rule':'Actual right hand/finger weighted vertices >= .95 handle or >= .94 pommel rim (audited wrist blend <= .052);  only handle triangles z[-.055,.049] or gold pommel rim z[-.055,-.045]. No blade/crossguard/arm waiver.'},indent=2),encoding='utf-8')
(OUT/'fit_checks.json').write_text(json.dumps(state,indent=2),encoding='utf-8')
spec=importlib.util.spec_from_file_location('production',ROOT/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp)
comp.setup_camera(600,8);sc.cycles.device='CPU';sc.render.use_motion_blur=False
comp.rs.set_view(sc,comp.CFG['render']['view_transform'],comp.CFG['render']['look']);cam=sc.camera
views=[('front',3,10,2.25),('side',1,12,2.25),('quarter',2,30,2.4),('grip',3,12,.85)]
for name,facing,elev,ortho in views:
 turn.rotation_euler.z=math.radians((3-facing)*45);bpy.context.view_layer.update()
 focus=Vector((0,0,.87)) if name!='grip' else turn.matrix_world@Vector((-.29,0,.89))
 angle=math.radians(elev);cam.location=focus+Vector((0,-5*math.cos(angle),5*math.sin(angle)));cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=ortho
 bpy.context.view_layer.update();comp.shot(OUT/f'blade_edge_{name}.png')
assert sha(source)==source_sha and sha(prior)==state['prior_shield_report_sha256']
state.update(images={p.name:sha(p) for p in OUT.glob('blade_edge_*.png')},renderer_sha256=sha(Path(comp.__file__)),helper_sha256=sha(Path(__file__)),source_unchanged=True,shield_matrix_preserved=[list(x) for x in shield_pose])
(OUT/'report.json').write_text(json.dumps(state,indent=2),encoding='utf-8');print('BLADE_ROLL_STILL_COMPLETE',flush=True)
