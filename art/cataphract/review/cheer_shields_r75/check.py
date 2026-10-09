"""Actual accepted shield surfaces on the complete protected mounted cheer."""
from pathlib import Path
import bpy,json,hashlib,sys,numpy as np
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/right_arm_guard_r1'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/cataphract/review/shield_collision_r71')]
import gear_kit as gk,controls,guard,common as c
from contact_geometry import crossing_pairs
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
case=json.loads((H/'case.json').read_text(encoding='utf-8'));receipt=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'))
source=R/case['source'];candidate=R/receipt['scene'];assert sha(source)==case['source_sha256'];assert sha(candidate)==receipt['scene_sha256']
def state():
 rows={}
 for n in ['Shared_Humanoid_CC0_Rig','AnimalArmature']:
  ob=bpy.data.objects[n];rows[n]=np.array([np.array(ob.matrix_world@b.matrix) for b in ob.pose.bones])
 for n in ['Cataphract_Shield','Cataphract_Lance','Cataphract_Mace']:
  rows[n]=np.array(bpy.data.objects[n].matrix_world)
 for n in ['Cataphract_Native_Cloth_Cloak_R1','Cataphract_Plume']:
  rows[n]=gk.world_mesh(bpy.data.objects[n])[0]
 return rows
def set_frame(f):
 bpy.context.scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update()
bpy.ops.wm.open_mainfile(filepath=str(source));expected=[]
for half in range(361):
 set_frame(half/2);expected.append(state())
 if half%120==0:print('## R75 protected source phase',half/2,flush=True)
bpy.ops.wm.open_mainfile(filepath=str(candidate));set_frame(0)
assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in receipt['original_source_meshes'].items())
assert all(c.material_hash(bpy.data.materials[n])==v for n,v in receipt['original_source_materials'].items())
for item in receipt['imported_shield_meshes']:
 assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in item.items())
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];setup=json.loads(rig['cataphract_arm_guard_setup'])
carrier=bpy.data.objects['Cataphract_Shield'];all_shields={n for v in receipt['variants'] for n in v['all_objects']}
def related(o):
 while o:
  if o.name=='Cataphract_Shield':return True
  o=o.parent
 return False
body=[o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and o.name not in all_shields and o.name!='Ground' and not related(o)]
# Test both original mounted weapons, including the currently hidden mace.
for name in ['Cataphract_Mace','Cataphract_Lance']:
 if bpy.data.objects[name] not in body:body.append(bpy.data.objects[name])
assert len(body)>15
locals=[]
for i,item in enumerate(receipt['variants']):
 data=np.load(W/f'local_{i:02d}.npz');locals.append([(data[f'{j}_vertices'],data[f'{j}_triangles']) for j in range(len(item['parts']))])
stats={v['key']:{'samples':0,'max_local_deviation_m':0.,'failures':[]} for v in receipt['variants']}
pose_error=0.;guard_failures=[]
for half in range(361):
 f=half/2;set_frame(f);actual=state()
 for n,v in actual.items():pose_error=max(pose_error,float(np.abs(v-expected[half][n]).max()))
 controls.validate(rig,setup);errors=[v for v in guard.inspect(rig)['failures'] if v!='rest elbow too high']
 if errors:guard_failures.append({'frame':f,'errors':errors})
 surfaces={o.name:gk.world_mesh(o) for o in body};bounds={n:(v.min(0),v.max(0)) for n,(v,t) in surfaces.items()};trees={}
 inv=np.array(carrier.matrix_world.inverted())
 for j,item in enumerate(receipt['variants']):
  st=stats[item['key']];st['samples']+=1;contacts={}
  for k,n in enumerate(item['parts']):
   v,t=gk.world_mesh(bpy.data.objects[n]);rest,tri=locals[j][k];assert np.array_equal(t,tri),(n,f,'topology changed')
   local=(np.column_stack([v,np.ones(len(v))])@inv.T)[:,:3]
   delta=float(np.max(np.abs(local-rest)));st['max_local_deviation_m']=max(st['max_local_deviation_m'],delta);assert delta<3e-6,(n,f,'deformed shield',delta)
   used=np.unique(t);lo=v[used].min(0);hi=v[used].max(0);tree=None
   for name,(bv,bt) in surfaces.items():
    blo,bhi=bounds[name]
    if np.any(hi<blo) or np.any(bhi<lo):continue
    if tree is None:tree=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
    if name not in trees:trees[name]=BVHTree.FromPolygons(bv.tolist(),bt.tolist(),all_triangles=True)
    count=crossing_pairs(v,t,bv,bt,tree.overlap(trees[name]))
    if count:contacts[n+' vs '+name]=count
  if contacts:st['failures'].append({'frame':f,'crossings':contacts})
 if half%60==0:print('## R75 all16 shield phases',f,'failed styles',sum(bool(v['failures']) for v in stats.values()),flush=True)
result={'scene_sha256':receipt['scene_sha256'],'source_sha256':case['source_sha256'],'integer_and_half_phases':361,'shield_samples':361*len(stats),'variants':stats,'checked_body_and_both_weapons':[o.name for o in body],'protected_rider_horse_weapon_cloth_max_error':pose_error,'original_meshes_materials_preserved':True,'native_guard_failures':guard_failures,'status':'NUMERICAL PASS ONLY' if not guard_failures and pose_error<2e-6 and not any(v['failures'] for v in stats.values()) else 'REVISE','scope':'Every accepted appearance, actual static MASK surface, 361 phases and both mounted weapons. Sampled triangle crossings only, not continuous/contained contacts or other actions/loadouts/game.'}
(H/'saved_checks.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
assert result['status']=='NUMERICAL PASS ONLY',[(n,v['failures'][:2]) for n,v in stats.items() if v['failures']]
print('## R75 full cheer all16 shield samples passed',flush=True)
