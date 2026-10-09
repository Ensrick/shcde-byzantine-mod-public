"""Reopen the persisted action; compare exact source poses and equipped cloth."""
from pathlib import Path
import bpy,numpy as np,json,hashlib,sys
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(R/'art/cataphract/candidates/right_arm_guard_r1'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/tools')]
import guard,controls,common as c,gear_kit as gk
p=W/'Cataphract_Cheer_R73_Review.blend'
receipt=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'))
assert hashlib.sha256(p.read_bytes()).hexdigest()==receipt['sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));scene=bpy.context.scene
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];setup=json.loads(rig['cataphract_arm_guard_setup'])
expected=np.load(p.with_suffix('.poses.npz'));maximum=0.;failures=[];contacts=[]
endpoint_error=max(float(np.abs(expected[n][0]-expected[n][-1]).max()) for n in expected.files)
assert endpoint_error<2e-6,('Persisted action fails rest recovery',endpoint_error)
mesh_changes=[n for n,v in receipt['protected_other_mesh_signatures'].items() if c.mesh_hash(bpy.data.objects[n])!=v]
material_changes=[n for n,v in receipt['materials'].items() if c.material_hash(bpy.data.materials[n])!=v]
assert not mesh_changes and not material_changes,(mesh_changes,material_changes)
def tree(ob):
 v,t=gk.world_mesh(ob);return BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
armor=[o for o in scene.objects if o.type=='MESH' and 'Quarter_Armor' in o.name and not o.hide_render]
assert armor
scene.frame_set(0);bpy.context.view_layer.update()
fingers={b.name:np.array(b.matrix_basis) for b in rig.pose.bones if any(s in b.name.lower() for s in ['thumb','index','middle','ring','pinky'])}
mace=bpy.data.objects['Cataphract_Mace'];glove=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2']
source_grip=set(tree(mace).overlap(tree(glove)));assert len(source_grip)==153
body_objects=[o for o in scene.objects if o.type=='MESH' and not o.hide_render and (o.name.startswith('Cataphract_Varangian') or 'Helmet' in o.name or 'Quarter_Armor' in o.name or o.name in ['Kenchoo_Body_CC0_Gaits_PROOF','Cataphract_Shield','Cataphract_R6_Curved_Saddle_Seat','Cataphract_R6_Curved_Pommel','Cataphract_R6_Curved_Cantle']) and o!=glove]
weapon_contacts=[];finger_error=0.
for half in range(361):
 f=half/2;scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update()
 controls.validate(rig,setup)
 errs=[v for v in guard.inspect(rig)['failures'] if v!='rest elbow too high']
 for n,m in fingers.items():finger_error=max(finger_error,float(np.abs(np.array(rig.pose.bones[n].matrix_basis)-m).max()))
 if errs:failures.append({'frame':f,'errors':errs})
 if half%2:continue
 index=half//2
 for name in expected.files:
  if name.startswith('PROP_'):a=np.array(bpy.data.objects[name[5:]].matrix_world)
  else:
   arm=bpy.data.objects[name];a=np.array([np.array(arm.matrix_world@b.matrix) for b in arm.pose.bones])
  maximum=max(maximum,float(np.abs(a-expected[name][index]).max()))
 cape=tree(bpy.data.objects['Cataphract_Native_Cloth_Cloak_R1'])
 weapon=tree(mace);hits_weapon={o.name:len(weapon.overlap(tree(o))) for o in body_objects}
 weapon_contacts.append({'frame':index,'body_triangle_pairs':{n:v for n,v in hits_weapon.items() if v},'source_grip_ids_changed':set(weapon.overlap(tree(glove)))!=source_grip})
 hits={o.name:len(cape.overlap(tree(o))) for o in armor}
 contacts.append({'frame':index,'cape_lamellar_triangle_pairs':{n:v for n,v in hits.items() if v}})
 if index%30==0:print('## reopened cheer phase',index,flush=True)
result={'scene_sha256':receipt['sha256'],'reopened_integer_samples':181,'native_guard_integer_and_half_samples':361,'maximum_protected_pose_error':maximum,'native_guard_failures':failures,'protected_other_mesh_signatures':len(receipt['protected_other_mesh_signatures']),'protected_other_mesh_changes':mesh_changes,'material_changes':material_changes,'cape_lamellar_contacts':contacts,'scope':'Integer persisted pose/mesh/material preservation, integer cape vs equipped lamellar, native guard at half phases. Not universal cloth/body contact certification or author approval.'}
result.update({'original_finger_basis_max_error':finger_error,'source_grip_triangle_pairs':len(source_grip),'weapon_body_and_grip_integer_checks':weapon_contacts})
result['saved_endpoint_matrix_max_error']=endpoint_error
(H/'reopen_check.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
assert maximum<5e-6,maximum
assert not failures,failures
assert finger_error<2e-6,finger_error
assert not any(v['body_triangle_pairs'] or v['source_grip_ids_changed'] for v in weapon_contacts),[v for v in weapon_contacts if v['body_triangle_pairs'] or v['source_grip_ids_changed']][:5]
assert not any(v['cape_lamellar_triangle_pairs'] for v in contacts),[v for v in contacts if v['cape_lamellar_triangle_pairs']][:5]
print('## reopened cheer gates passed',flush=True)
