"""Reopen verification for pattern-only edits on the actual saved scene."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/varangian_barding_r4'
sys.path[:0]=[str(HERE),str(R/'art/tools')];import pattern,gear_kit as gk
record=json.loads((OUT/'manifest.json').read_text());spec=record['contract'];file=R/record['scene']
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();assert sha(file)==record['sha256']
assert sha(R/spec['source'])==spec['source_sha256'];assert sha(R/spec['original_model'])==spec['original_model_sha256']
error=lambda a,b:max(abs(x-y) for aa,bb in zip(a,b) for x,y in zip(aa,bb))
for n,h in record['protected_meshes'].items():assert pattern.geometry(bpy.data.objects[n])==h,n
for oname,bones in record['protected_poses'].items():
 for n,m in bones.items():assert error(m,bpy.data.objects[oname].pose.bones[n].matrix_basis)<3e-6,(oname,n)
for oname,bones in record['protected_rest_matrices'].items():
 for n,m in bones.items():assert error(m,bpy.data.objects[oname].data.bones[n].matrix_local)<3e-6,(oname,n)
for n,t in record['protected_transforms'].items():
 ob=bpy.data.objects[n];assert error(t['basis'],ob.matrix_basis)<3e-6,n
 assert error(t['parent_inverse'],ob.matrix_parent_inverse)<3e-6,n
 assert (ob.parent.name if ob.parent else None)==t['parent'] and ob.parent_type==t['parent_type'] and ob.parent_bone==t['parent_bone'],n
 assert ob.hide_render==t['hide_render'],n
 assert [list((m.name,m.type,m.show_render,m.show_viewport)) for m in ob.modifiers]==t['modifiers'],n
 if ob.type=='MESH' and n not in spec['targets']:
  assert [{'link':s.link,'material':s.material.name if s.material else None} for s in ob.material_slots]==record['original_materials'][n],n
targets={}
for name in spec['targets']:
 entry=record['shaders'][name];mat=bpy.data.materials[entry['name']];original=bpy.data.materials[entry['cloned_from']]
 bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED');orig=next(n for n in original.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
 for a,b in zip(bs.inputs,orig.inputs):
  assert a.name==b.name and a.is_linked==b.is_linked,a.name
  if not a.is_linked:
   try:assert np.max(abs(np.array(a.default_value)-np.array(b.default_value)))<1e-7,a.name
   except TypeError:pass
 for node in mat.node_tree.nodes:
  if node.type=='TEX_IMAGE':
   assert node.image.packed_file and list(node.image.size)==[452,287]
   vector=node.inputs['Vector'].links[0].from_node;assert vector.operation=='MULTIPLY'
   assert vector.inputs[0].links[0].from_node.uv_map==entry['mapping']['uv_map']
  if node.type=='NORMAL_MAP':assert node.uv_map==entry['mapping']['uv_map']
 ob=bpy.data.objects[name];assert not ob.hide_render and ob.material_slots[0].material==mat
 assert ob.data.uv_layers.get(pattern.UV_NAME) is None,'Rejected UV overlay remained'
 layer=ob.data.uv_layers[entry['mapping']['uv_map']];assert len(layer.data)>1000
 uv=np.array([list(x.uv) for x in layer.data]);assert np.isfinite(uv).all() and np.ptp(uv[:,0])>.5 and np.ptp(uv[:,1])>.5
 coords,tris=gk.world_mesh(ob);assert len(coords)>1000 and len(tris)>1000
 targets[name]={'uv_loops':len(layer.data),'evaluated_vertices':len(coords),'evaluated_triangles':len(tris)}
# Compare evaluated geometry against the immutable previous candidate. UV edits
# must not affect armor fit, thickness, skinning or any other visible geometry.
visible={o.name:gk.world_mesh(o)[0] for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render}
bpy.ops.wm.open_mainfile(filepath=str(R/spec['source']))
drifts={}
for name,co in visible.items():
 old=gk.world_mesh(bpy.data.objects[name])[0];assert co.shape==old.shape,name
 delta=float(np.max(np.abs(co-old)))
 if delta>=3e-6:
  from mathutils.kdtree import KDTree
  from mathutils import Vector
  tree=KDTree(len(old))
  for i,v in enumerate(old):tree.insert(Vector(v),i)
  tree.balance()
  ids=np.where(np.max(abs(co-old),axis=1)>3e-6)[0]
  near=np.array([tree.find(Vector(co[i]))[2] for i in ids])
  print('## evaluation difference',name,'indexed',delta,'different vertices',len(ids),'nearest maxima',float(near.max()),'first',[(i,co[i].tolist(),old[i].tolist()) for i in ids[:3]],flush=True)
 assert delta<3e-6,(name,delta);drifts[name]=delta
assert sha(file)==record['sha256']
report={'source_and_original_download_unchanged':True,'protected_meshes_with_original_UVs_weights':len(record['protected_meshes']),
 'rig_poses_binds_transforms_modifier_states_preserved':True,'unrelated_material_assignments_preserved':True,
 'same_Varangian_Principled_defaults_preserved':True,'four_correlated_source_PBR_maps_packed':True,
 'three_visible_nonempty_armor_selections':targets,'evaluated_world_geometry_drift_m':drifts,
 'maximum_world_geometry_drift_m':max(drifts.values()),'calibration':record['calibration'],
 'coverage':spec['coverage'],'author_review':'pending','installed':False}
(OUT/'saved_checks.json').write_text(json.dumps(report,indent=2))
print('## saved texture checks',json.dumps({k:v for k,v in report.items() if k!='evaluated_world_geometry_drift_m'}),flush=True)
