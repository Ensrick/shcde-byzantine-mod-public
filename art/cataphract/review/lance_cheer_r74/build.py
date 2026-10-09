"""Switch only the held prop on the exact accepted complete mace cheer."""
from pathlib import Path
import bpy,json,hashlib,sys,numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent; R=H.parents[3]; W=H/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/right_arm_guard_r1'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,controls,guard,common as c
case=json.loads((H/'case.json').read_text(encoding='utf-8'))
source=R/case['source']; mount_path=R/case['mount']
assert hashlib.sha256(source.read_bytes()).hexdigest()==case['sha256']
assert hashlib.sha256(mount_path.read_bytes()).hexdigest()==case['mount_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']; horse=bpy.data.objects['AnimalArmature']
socket=bpy.data.objects['Cataphract_Right_Palm_Socket_R1']
mace=bpy.data.objects['Cataphract_Mace']; lance=bpy.data.objects['Cataphract_Lance']
glove=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']
mesh_hashes={o.name:c.mesh_hash(o) for o in scene.objects if o.type=='MESH'}
materials={m.name:c.material_hash(m) for m in bpy.data.materials}
finger_basis={b.name:np.array(b.matrix_basis) for b in rig.pose.bones if any(s in b.name.lower() for s in ['thumb','index','middle','ring','pinky'])}
mount=Matrix(json.loads(mount_path.read_text(encoding='utf-8'))['mount'])
lance.parent=socket;lance.matrix_parent_inverse=Matrix.Identity(4);lance.matrix_basis=mount
mace.hide_render=True;mace.hide_set(True);lance.hide_render=False;lance.hide_set(False)
setup=json.loads(rig['cataphract_arm_guard_setup'])
def tree(ob):
 v,t=gk.world_mesh(ob); return BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
body=[o for o in scene.objects if o.type=='MESH' and not o.hide_render and (o.name.startswith('Cataphract_Varangian') or 'Helmet' in o.name or 'Quarter_Armor' in o.name or o.name in ['Kenchoo_Body_CC0_Gaits_PROOF','Cataphract_Shield','Cataphract_R6_Curved_Saddle_Seat','Cataphract_R6_Curved_Pommel','Cataphract_R6_Curved_Cantle','Cataphract_Native_Cloth_Cloak_R1','Cataphract_Plume']) and o!=glove]
assert len(body)>10
scene.frame_set(0);bpy.context.view_layer.update()
source_grip=set(tree(lance).overlap(tree(glove)))
rows=[]; errors=[]; grip_error=0.;finger_error=0.;bounds=[]
phases=list(range(0,181,15))
for f in phases:
 scene.frame_set(f);bpy.context.view_layer.update();controls.validate(rig,setup)
 errs=[v for v in guard.inspect(rig)['failures'] if v!='rest elbow too high']
 if errs:errors.append({'frame':f,'errors':errs})
 for n,m in finger_basis.items():finger_error=max(finger_error,float(np.abs(np.array(rig.pose.bones[n].matrix_basis)-m).max()))
 grip_error=max(grip_error,(lance.matrix_world@Vector((0,0,1.375))-socket.matrix_world@(mount@Vector((0,0,1.375)))).length)
 pole=tree(lance); contacts={o.name:len(pole.overlap(tree(o))) for o in body}
 rows.append({'frame':f,'contacts':{n:v for n,v in contacts.items() if v},'grip_ids_changed':set(pole.overlap(tree(glove)))!=source_grip})
 v,t=gk.world_mesh(lance); bounds.append({'frame':f,'min':v.min(axis=0).tolist(),'max':v.max(axis=0).tolist()})
 print('## lance cheer probe',f,rows[-1]['contacts'],flush=True)
assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in mesh_hashes.items())
assert all(c.material_hash(bpy.data.materials[n])==v for n,v in materials.items())
result={'source_sha256':case['sha256'],'mount_sha256':case['mount_sha256'],'checked_body_meshes':[o.name for o in body],'source_grip_triangle_pairs':len(source_grip),'grip_station_m':1.375,'grip_error_m':grip_error,'finger_basis_max_error':finger_error,'guard_failures':errors,'samples':rows,'lance_bounds':bounds,'protected_meshes':mesh_hashes,'materials':materials,'scope':'Initial 13-phase native clearance probe, not complete action certification.'}
(H/'probe.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
scene.frame_set(0);bpy.context.view_layer.update()
p=W/'Cataphract_Lance_Cheer_R74_Review.blend';bpy.ops.wm.save_as_mainfile(filepath=str(p))
(H/'scene_receipt.json').write_text(json.dumps({'scene':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'source_sha256':case['sha256'],'status':'PROPOSED lance cheer; native clearance and author review pending','fps':40,'period_frames':180},indent=2)+'\n',encoding='utf-8')
assert not errors and finger_error<2e-6 and grip_error<2e-6
assert not any(v['contacts'] or v['grip_ids_changed'] for v in rows),[v for v in rows if v['contacts'] or v['grip_ids_changed']]
print('## lance cheer prop-only probe passed',flush=True)
