"""Fresh-file preservation/contact samples. This is not artistic approval."""
import bpy,sys,json,ast,hashlib,math,numpy as np
from pathlib import Path
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent;ART=UNIT.parent;OUT=HERE/'r2'
sys.path[:0]=[str(ART/'tools'),str(ART/'hoplite/actions'),str(UNIT/'carry_candidate')]
import anim_cookbook as ac,gear_kit as gk,b1_common as b1,closer_carry_common as cc
kind=next((s for s in sys.argv if s in ('arrow','forward')),'arrow')
r=json.loads((OUT/f'{kind}_receipt.json').read_text(encoding='utf-8'))
nodes=ast.parse((UNIT/'carry_candidate/audit_r2.py').read_text(encoding='utf-8')).body
exec(compile(ast.Module(body=[n for n in nodes if isinstance(n,ast.FunctionDef) and n.name in ('material','capture')],type_ignores=[]),'<fingerprints>','exec'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def snapshot():
 rig=bpy.data.objects[b1.RIG]
 return {'assets':capture(),'materials':{m.name:material(m) for m in bpy.data.materials},'images':{i.name:[hashlib.sha256(p.packed_file.data).hexdigest() for p in i.packed_files] for i in bpy.data.images},'bind':{b.name:tuple(v for row in b.matrix_local for v in row) for b in rig.data.bones},'modifiers':{o.name:[(m.name,m.type,m.show_viewport,m.show_render,getattr(m,'vertex_group',None),getattr(m,'invert_vertex_group',None),getattr(getattr(m,'object',None),'name',None)) for m in o.modifiers] for o in bpy.data.objects},'parents':{o.name:(o.parent.name if o.parent else None,o.parent_type,o.parent_bone,tuple(v for row in o.matrix_parent_inverse for v in row),tuple(o.scale) if o.name!='Sol_Hand_Siphon' else ()) for o in bpy.data.objects}}
bpy.ops.wm.open_mainfile(filepath=r['source']);base=snapshot();rig=bpy.data.objects[b1.RIG]
ac.play(rig,bpy.data.actions['FS_Alert_Idle_R1']);bpy.context.scene.frame_set(1)
fingers={n:rig.pose.bones[n].matrix_basis.copy() for n in b1.FINGERS};scales={n:tuple(p.scale) for n,p in rig.pose.bones.items()};lengths={n:(p.tail-p.head).length for n,p in rig.pose.bones.items()}
bpy.ops.wm.open_mainfile(filepath=r['candidate']);final=snapshot()
assert all(final['assets'][0].get(n)==h for n,h in base['assets'][0].items()),'Original mesh/UV/weights/material slots changed'
assert all(final['assets'][1].get(n)==h for n,h in base['assets'][1].items()),'Original action changed'
for field in ('materials','images','modifiers','parents'):
 assert all(final[field].get(n)==v for n,v in base[field].items()),('Original '+field+' changed')
assert final['bind']==base['bind']
expected_meshes={r['objects']['drop'],r['objects']['blood']}|({r['objects']['arrow']} if r['objects']['arrow'] else set())
assert set(final['assets'][0])-set(base['assets'][0])==expected_meshes
if kind=='forward':assert json.loads((OUT/'forward_bake.json').read_text())['poses']==json.loads((HERE/'r1/forward_bake.json').read_text())['poses'],'Accepted melee body changed'
rig=bpy.data.objects[b1.RIG];scene=bpy.context.scene;prop=bpy.data.objects[r['objects']['held']];drop=bpy.data.objects[r['objects']['drop']];blood=bpy.data.objects[r['objects']['blood']]
ac.play(rig,bpy.data.actions[r['actions']['body']]);ac.play(prop,bpy.data.actions[r['actions']['held']]);ac.play(drop,bpy.data.actions[r['actions']['drop']])
visible=[o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and o not in (prop,drop,blood) and not any(s in o.name for s in ('Death','Blood','Ground')) and (any(m.type=='ARMATURE' and m.object==rig for m in o.modifiers) or (o.parent==rig and o.parent_bone=='Head'))]
assert len(visible)>5
cc.GRIPS['l']-=Vector((0,0,.27));rows=[];corpse=None;contacts=[];arrow=bpy.data.objects.get(r['objects']['arrow']) if r['objects']['arrow'] else None
collision_targets=[bpy.data.objects[n] for n in ('FS_Fantasy_Scaled_Torso_Skirt','Male_Peasant_Legs','Male_Peasant_Feet','CC0_Head_Only','IB_Helmet10_shell') if n in bpy.data.objects];assert len(collision_targets)>=3
for i in range(477):
 t=1+i*.25;scene.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update()
 assert all(gk.matrix_error(rig.pose.bones[n].matrix_basis,m)<1e-5 for n,m in fingers.items()),('Finger changed',t)
 assert all(max(abs(v-w) for v,w in zip(rig.pose.bones[n].scale,s))<1e-6 for n,s in scales.items())
 length_error=max((abs((p.tail-p.head).length-lengths[n]),n) for n,p in rig.pose.bones.items())
 assert length_error[0]<1e-4,('Posed bone length changed by more than 0.1 mm',t,length_error)
 mins={o.name:float(ac.world_mesh(o)[0][:,2].min()) for o in visible}
 if not prop.hide_render:mins[prop.name]=float(ac.world_mesh(prop)[0][:,2].min())
 if not drop.hide_render:mins[drop.name]=float(ac.world_mesh(drop)[0][:,2].min())
 grip=None
 if t==r['release']:
  release_grip=max(g['grip_error_mm'] for g in cc.measurements(rig,drop).values());assert release_grip<1.,('Drop does not start at the hand grip',release_grip)
 if t<r['release']:
  grip=max(g['grip_error_mm'] for g in cc.measurements(rig,prop).values());assert grip<1.,(t,grip)
 assert prop.hide_render==(t>=r['release']) and drop.hide_render==(t<r['release'])
 assert blood.hide_render==(t<r['settled_frame'])
 assert blood.parent is None and max(abs((blood.matrix_world@v.co).z-r['blood']['plane_world_z']) for v in blood.data.vertices)<1e-6
 if arrow:
  mount=(rig.matrix_world@rig.pose.bones['spine_03'].matrix).inverted()@arrow.matrix_world
  assert gk.matrix_error(mount,Matrix(r['arrow']['chest_mount']))<1e-5 and not arrow.hide_render
 if t>=r['settled_frame']:
  now={p.name:p.matrix.copy() for p in rig.pose.bones}|{'dropped_siphon':drop.matrix_world.copy()}
  if corpse is None:corpse=now
  assert max(gk.matrix_error(now[n],m) for n,m in corpse.items())<1e-6,'Corpse moves during final hold'
 if t.is_integer() and r['release']<=t<=r['settled_frame']:
  trees=gk.FrameTrees();hit={o.name:trees.overlap(drop,o) for o in collision_targets}
  if any(hit.values()):contacts.append({'frame':t,'crossing_triangle_pairs':hit})
 rows.append({'frame':t,'minimum_clearance_mm':(min(mins.values())-b1.GROUND_Z)*1000,'lowest_object':min(mins,key=mins.get),'held_grip_error_mm':grip,'posed_length_error_mm':length_error[0]*1000})
 if i%100==0:print('DEATH AUDIT SAMPLE',kind,t,rows[-1]['minimum_clearance_mm'],flush=True)
report={'source_sha256':sha(r['source']),'candidate_sha256':sha(r['candidate']),'protected_meshes':len(base['assets'][0]),'original_actions_preserved':len(base['assets'][1]),'new_actions':sorted(set(final['assets'][1])-set(base['assets'][1])),'materials_preserved':len(base['materials']),'packed_images_preserved':sum(bool(x) for x in base['images'].values()),'bind_modifiers_parenting_scales_fingers_and_bone_lengths_preserved':True,'quarter_frame_samples':len(rows),'ground_test_objects':[o.name for o in visible]+[prop.name,drop.name],'minimum_ground_clearance_mm':min(x['minimum_clearance_mm'] for x in rows),'pre_release_grip_max_error_mm':max(x['held_grip_error_mm'] or 0 for x in rows),'released_prop_body_triangle_crossings':contacts,'collision_targets':[o.name for o in collision_targets],'corpse_hold':[r['settled_frame'],r['range'][1]],'blood_ground_and_final_visibility_checked':True,'arrow_chest_mount_checked':bool(arrow),'limitations':['Body ragdoll uses floor-contact proxies without body self-collision. Separate siphon Bullet bake uses compound weapon hulls and smooth animated body capsules; hands/arms excluded.','Released prop crossing checks at integer frames; no containment or continuous-collision proof.','Garment self-contact and calibrated anatomical limits are not comprehensively tested.','Rigid plume/skirts, no cloth simulation in this round.','Candidate requires author review; no export or install.']}
report['approved_melee_body_bake_exactly_preserved']=kind=='forward'
report['release_grip_error_mm']=release_grip
report['largest_posed_bone_length_error_mm']=max(x['posed_length_error_mm'] for x in rows)
report['posed_length_tolerance_mm']=.1
(OUT/f'{kind}_fresh_audit.json').write_text(json.dumps({'report':report,'samples':rows},indent=2),encoding='utf-8')
assert report['source_sha256']==r['source_sha256'] and report['candidate_sha256']==r['candidate_sha256']
assert sha(HERE/'build_r2.py')==r['builder_sha256'] and sha(OUT/f'{kind}_bake.json')==r['bake_sha256']
assert report['minimum_ground_clearance_mm']>=-.5,('Sampled ground penetration',report['minimum_ground_clearance_mm'])
assert not contacts,('Dropped siphon body intersections',contacts)
assert sha(OUT/f'{kind}_drop.json')==r['drop_sha256']
print('FRESH DEATH AUDIT PASS',kind,json.dumps({k:v for k,v in report.items() if k not in ('ground_test_objects','limitations')}),flush=True)
