"""Check the persisted keyed R58 scene at all integer samples after reopening."""
from pathlib import Path
import bpy,numpy as np,json,hashlib,sys
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/cataphract/candidates/right_arm_guard_r1'))
import guard
sys.path.insert(0,str(REPO/'art/cataphract/candidates/rear_trim_r7'))
import common as c
W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/soft_melee_cape_r58')
p=W/'Cataphract_Soft_Melee_Cape_R58.blend'
r=json.loads(p.with_suffix('.json').read_text())
assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));scene=bpy.context.scene
mesh_changes=[name for name,value in r['protected_other_mesh_signatures'].items() if c.mesh_hash(bpy.data.objects[name])!=value]
assert not mesh_changes,mesh_changes
expected=np.load(p.with_suffix('.poses.npz'))
maximum=0.;failures=[];contacts=[]
def tree(ob):
 ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh();mesh.calc_loop_triangles()
 vertices=[ev.matrix_world@v.co for v in mesh.vertices];triangles=[tuple(t.vertices) for t in mesh.loop_triangles]
 ev.to_mesh_clear()
 return BVHTree.FromPolygons(vertices,triangles,all_triangles=True)
armor=[o for o in scene.objects if o.type=='MESH' and 'Quarter_Armor' in o.name and not o.hide_render]
assert armor,'Missing equipped armor contact selection'
for f in range(73):
 scene.frame_set(f);bpy.context.view_layer.update()
 for name in expected.files:
  if name.startswith('PROP_'):
   a=np.array(bpy.data.objects[name[5:]].matrix_world)
   maximum=max(maximum,float(np.abs(a-expected[name][f]).max()))
   continue
  rig=bpy.data.objects[name]
  a=np.array([np.array(rig.matrix_world@bone.matrix) for bone in rig.pose.bones])
  maximum=max(maximum,float(np.abs(a-expected[name][f]).max()))
 errors=[e for e in guard.inspect(bpy.data.objects['Shared_Humanoid_CC0_Rig'])['failures'] if e!='rest elbow too high']
 if errors:failures.append({'frame':f,'errors':errors})
 cape=tree(bpy.data.objects['Cataphract_Native_Cloth_Cloak_R1'])
 hits=sum(len(cape.overlap(tree(ob))) for ob in armor)
 contacts.append({'frame':f,'cape_lamellar_triangle_pairs':hits})
assert maximum<5e-6,maximum
assert not failures,failures
assert not any(p['cape_lamellar_triangle_pairs'] for p in contacts),contacts
result={'scene_sha256':r['sha256'],'reopened_integer_samples':73,'maximum_protected_pose_error':maximum,
        'native_attack_guard_failures':failures,'cape_lamellar_contacts':contacts,
        'scope':'Saved source pose preservation and cape vs equipped lamellar at integer samples; not all cloth/body contacts or author approval.'}
result['protected_other_mesh_signatures']=len(r['protected_other_mesh_signatures'])
result['protected_other_mesh_changes']=mesh_changes
(W/'reopen_check.json').write_text(json.dumps(result,indent=2))
print('## R58 reopened',json.dumps(result),flush=True)
