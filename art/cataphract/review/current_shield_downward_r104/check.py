"""Read-only complete-action gear append diagnostics, not a universal fit verdict."""
from pathlib import Path
import bpy,json,hashlib,sys,importlib.util,math
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/cataphract/review/shield_collision_r71')]
import gear_kit as gk,common as c
sys.path.insert(0,str(R/'art/cataphract/candidates/right_arm_guard_r1'))
import controls,guard
from contact_geometry import crossing_pairs
def read(p):return json.loads(p.read_text(encoding='utf8'))
def write(p,v):p.write_text(json.dumps(v,indent=2)+'\n',encoding='utf8')
def set_frame(f):bpy.context.scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update()
rec=read(H.parent/'scale_actions_r94/downward_scene_receipt.json');source=R/rec['scene'];assert c.sha(source)==rec['scene_sha256']
catalog=read(H.parent/'shield_packages_r100/catalog.json')
spec=importlib.util.spec_from_file_location('r104_explicit_shield_loader',H.parent/'shield_packages_r100/load.py');loader=importlib.util.module_from_spec(spec);spec.loader.exec_module(loader)
bpy.ops.wm.open_mainfile(filepath=str(source));set_frame(0)
original_mesh={o.name:c.mesh_hash(o) for o in bpy.data.objects if o.type=='MESH'}
original_material={m.name:c.material_hash(m) for m in bpy.data.materials}
assert all(original_mesh[n]==v for n,v in rec['all_saved_mesh_hashes'].items())
inventory=read(H/'inventory.json');body_names=[x['name'] for x in inventory['meshes'] if x['visible'] and not x['shield_related'] and x['name']!='Ground'];assert len(body_names)>30
source_shield_names=[x['name'] for x in inventory['meshes'] if x['visible'] and x['shield_related']];assert len(source_shield_names)==3,source_shield_names
rig_names=['Shared_Humanoid_CC0_Rig','AnimalArmature'];equipment_names=['Cataphract_Shield','Cataphract_Lance','Cataphract_Mace']
def state():
 out={}
 for n in rig_names:
  o=bpy.data.objects[n];a=np.array([np.array(o.matrix_world@b.matrix) for b in o.pose.bones],dtype=np.float64);out[n]=hashlib.sha256(a.tobytes()).hexdigest()
 for n in equipment_names:out[n]=hashlib.sha256(np.array(bpy.data.objects[n].matrix_world,dtype=np.float64).tobytes()).hexdigest()
 for n in body_names:
  a,t=gk.world_mesh(bpy.data.objects[n]);assert np.isfinite(a).all();out[n]=hashlib.sha256(a.tobytes()+t.tobytes()).hexdigest()
 return out
expected=[]
for half in range(201):
 set_frame(half/2);expected.append(state())
 if half%64==0:print('## R104 protected original phase',half/2,flush=True)
write(W/'original_evaluated_signatures.json',expected)
set_frame(0);carrier=bpy.data.objects['Cataphract_Shield'];before=set(bpy.data.objects);variants=[]
for entry in catalog['entries']:
 pack=loader.append_variant(entry['key'],carrier);variants.append(pack)
assert set(bpy.data.objects)-before=={x for pack in variants for x in [pack['anchor'],*pack['parts']]}
for n in source_shield_names:bpy.data.objects[n].hide_render=True
for pack in variants:
 for o in pack['parts']:o.hide_render=pack['entry']['key']!='almond_kite/chevrons_white'
assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in original_mesh.items())
assert all(c.material_hash(bpy.data.materials[n])==v for n,v in original_material.items())
material_refs={o.name:tuple(m.name if m else None for m in o.data.materials) for pack in variants for o in pack['parts']}
for pack in variants:
 for o in pack['parts']:assert c.mesh_hash(o)==pack['entry']['mesh_checks'][o.name]['mesh_hash']
href=Vector(read(H.parent/'shield_elbow_r81/baseline_and_reference.json')['reference']['hinge_upper_local'])
relative=Matrix(read(H.parent/'scale_movement_r92/shield_mount_reference.json')['forearm_relative'])
local_refs={}
for pack in variants:
 for o in pack['parts']:
  v,t=gk.world_mesh(o);local_refs[o.name]={'vertices':(np.c_[v,np.ones(len(v))]@np.array(carrier.matrix_world.inverted()).T)[:,:3].tolist(),'triangles':t.tolist()}
write(W/'package_carrier_local_geometry.json',local_refs)
stats={p['entry']['key']:{'samples':0,'max_rigid_carrier_surface_error_m':0.,'crossing_phases':[]} for p in variants}
states=[];max_mount=0.;hinges=[];baseline=[]
arm_rig=bpy.data.objects[rig_names[0]];arm_setup=json.loads(arm_rig['cataphract_arm_guard_setup'])
def contact(v,t,surfaces,bounds,trees):
 used=np.unique(t);lo=v[used].min(0);hi=v[used].max(0);shield_tree=None;contacts={}
 for name,(bv,bt) in surfaces.items():
  blo,bhi=bounds[name]
  if np.any(hi<blo) or np.any(bhi<lo):continue
  if shield_tree is None:shield_tree=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
  if name not in trees:trees[name]=BVHTree.FromPolygons(bv.tolist(),bt.tolist(),all_triangles=True)
  count=crossing_pairs(v,t,bv,bt,shield_tree.overlap(trees[name]))
  if count:contacts[name]=count
 return contacts
for half in range(201):
 f=half/2;set_frame(f);controls.validate(arm_rig,arm_setup);faults=[x for x in guard.inspect(arm_rig)['failures'] if x!='rest elbow too high'];assert not faults,(f,faults);actual=state();assert actual==expected[half],(f,'native actor/equipment/cloth signature changed')
 pb=bpy.data.objects[rig_names[0]].pose.bones;u=(pb['lowerarm_l'].head-pb['upperarm_l'].head).normalized();lo=(pb['hand_l'].head-pb['lowerarm_l'].head).normalized();hinge=u.cross(lo).normalized().dot((pb['upperarm_l'].matrix.to_3x3()@href).normalized());assert hinge>.99,(f,'shield elbow reversed');hinges.append(hinge)
 mount=float(np.abs(np.array(carrier.matrix_world)-np.array(bpy.data.objects[rig_names[0]].matrix_world@pb['lowerarm_l'].matrix@relative)).max());max_mount=max(max_mount,mount);assert mount<2e-6
 surfaces={n:gk.world_mesh(bpy.data.objects[n]) for n in body_names};bounds={n:(v[np.unique(t)].min(0),v[np.unique(t)].max(0)) for n,(v,t) in surfaces.items()};trees={}
 native_contacts={}
 for n in source_shield_names:
  v,t=gk.world_mesh(bpy.data.objects[n]);q=contact(v,t,surfaces,bounds,trees)
  if q:native_contacts[n]=q
 if native_contacts:baseline.append({'frame':f,'crossings':native_contacts})
 for pack in variants:
  st=stats[pack['entry']['key']];st['samples']+=1;contacts={}
  for o in pack['parts']:
   v,t=gk.world_mesh(o);ref=local_refs[o.name];nt=np.asarray(ref['triangles']);lv=np.asarray(ref['vertices']);nv=(np.c_[lv,np.ones(len(lv))]@np.array(carrier.matrix_world).T)[:,:3];assert np.array_equal(t,nt),(o.name,f,'topology mismatch');delta=float(np.abs(v-nv).max());assert delta<3e-6,(o.name,f,'package lost rigid native mount',delta);st['max_rigid_carrier_surface_error_m']=max(st['max_rigid_carrier_surface_error_m'],delta)
   q=contact(v,t,surfaces,bounds,trees)
   if q:contacts[o.name]=q
  if contacts:st['crossing_phases'].append({'frame':f,'crossings':contacts})
 if half%32==0:
  write(H/'progress.json',{'stage':'checking_current_lance','frame':f,'total_phases':201,'job':read(W/'job.json'),'crossing_styles':sum(bool(s['crossing_phases']) for s in stats.values())})
  print('## R104 current whole-action phase',f,'crossing styles',sum(bool(s['crossing_phases']) for s in stats.values()),flush=True)
assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in original_mesh.items())
assert all(c.material_hash(bpy.data.materials[n])==v for n,v in original_material.items())
assert all(tuple(m.name if m else None for m in bpy.data.objects[n].data.materials)==v for n,v in material_refs.items())
assert c.sha(source)==rec['scene_sha256']
for e in catalog['entries']:assert c.sha(R/e['library'])==e['sha256']
dest=W/'Cataphract_Current_Shield_Downward_R104_DIAGNOSTIC.blend';assert not dest.exists();set_frame(0);bpy.ops.wm.save_as_mainfile(filepath=str(dest))
result={'source':rec['scene'],'source_sha256':rec['scene_sha256'],'candidate':dest.relative_to(R).as_posix(),'candidate_sha256':c.sha(dest),'integer_and_half_phases':201,'original_meshes':original_mesh,'original_materials':original_material,'body_surfaces':body_names,'protected_evaluated_actor_surface_count':len(body_names),'package_carrier_local_geometry':'_work/package_carrier_local_geometry.json','native_visible_shield_baseline':baseline,'hidden_for_candidate':source_shield_names,'all_actor_rig_equipment_cloth_evaluated_signatures_exact':True,'minimum_source_calibrated_elbow_hinge_dot':min(hinges),'max_forearm_carrier_error':max_mount,'variants':stats,'status':'DIAGNOSTIC_CROSSINGS_NEED_REVIEW' if any(s['crossing_phases'] for s in stats.values()) else 'SAMPLED_SURFACE_CHECKS_PASS_ONLY','limits':'All16 gear-only libraries on exact R94 current scale downward lance;201 integer/half phases. R94 downward has no hidden full shield catalog; each appended surface is checked against its own frozen frame-zero carrier-local geometry and exact R100 library raw signatures, not an absent original counterpart. Actual narrow-phase surface crossings, no continuous/containment/positive palm/strap-grip certification. Current actor/horse/cloth/plume unchanged. No new pose, physics, animation approval or production export/install.'}
write(H/'checks.json',result);write(H/'progress.json',{'stage':'native_checks_complete','job':None,'crossing_styles':sum(bool(s['crossing_phases']) for s in stats.values()),'pending':['native multi-angle self-review','backup and owned evidence commit','author outfit/gear contact review']})
print('## R104 complete',result['status'],'max original shield error',max(s['max_rigid_carrier_surface_error_m'] for s in stats.values()),flush=True)
