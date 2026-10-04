"""Saved geometry/preservation and actual toe/stirrup clearance comparison."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path[:0]=[str(H.parent/'design_r15'),str(R/'art/tools'),str(R/'art/cataphract/candidates/right_arm_guard_r1')]
import preservation as pv,gear_kit as gk,controls
controls.PREFIX='MAM_R19_';controls.ROT='Mameluke calibrated joint bounds';controls.LOC='Mameluke no joint translation';controls.SCALE='Mameluke no limb stretch'
m=json.loads((H/'manifest.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();name=m['changed_object'];ids=set(m['changed_vertices']);eligible=set(i for r in m['foot_regions'] for i in r['vertices'])
def val(v):
 if v is None or isinstance(v,(str,float,int,bool)):return v
 if hasattr(v,'name'):return v.name
 try:return list(v)
 except:return str(v)
def graph(mat):return {'nodes':[(n.name,n.bl_idname,[(i.name,val(i.default_value)) for i in n.inputs if hasattr(i,'default_value')],n.image.name if n.type=='TEX_IMAGE' and n.image else None) for n in mat.node_tree.nodes],'links':[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in mat.node_tree.links]}
def contact(ob):
 co,tris=gk.world_mesh(ob);assert len(co)==len(ob.data.vertices)
 toe=[list(t) for t in tris if all(int(i) in eligible for i in t) and any(int(i) in ids for i in t)];assert len(toe)>100
 tree=BVHTree.FromPolygons(co.tolist(),toe,all_triangles=True)
 targets=['Cataphract_R6_Original_Straps_Stirrups','Kenchoo_Body_CC0_Gaits_PROOF','Cataphract_R6_Front_Quarter_Armor']
 return {n:len(tree.overlap(gk.world_bvh(bpy.data.objects[n]))) for n in targets},co,tris
src=Path(m['source']);assert sha(src)==m['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));bpy.context.view_layer.update()
geo=pv.geometry_snapshot();poses=pv.poses();rests={o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
world={o.name:o.matrix_world.copy() for o in bpy.context.scene.objects};flags={o.name:(o.hide_render,o.hide_viewport,o.hide_get()) for o in bpy.context.scene.objects}
mats={mat.name:graph(mat) for mat in bpy.data.materials if mat.use_nodes};bindings={o.name:[s.material.name if s.material else None for s in o.material_slots] for o in bpy.context.scene.objects if o.type=='MESH'}
ob=bpy.data.objects[name];oldco=[v.co.copy() for v in ob.data.vertices];oldnorm=[n.vector.copy() for n in ob.data.corner_normals];encoded_normals=[tuple(v.value) for v in ob.data.attributes['custom_normal'].data];topo=([list(f.vertices) for f in ob.data.polygons],[f.material_index for f in ob.data.polygons]);uvs=[[list(v.uv) for v in l.data] for l in ob.data.uv_layers];weights=[[(g.group,g.weight) for g in v.groups] for v in ob.data.vertices];groups=[g.name for g in ob.vertex_groups]
before,bco,btris=contact(ob)
p=Path(m['candidate']);assert sha(p)==m['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));bpy.context.view_layer.update();ob=bpy.data.objects[name];now=pv.geometry_snapshot()
for n,g in geo.items():
 if n!=name:assert now[n]==g,n
assert pv.poses()==poses
assert rests=={o.name:{b.name:list(map(list,b.matrix_local)) for b in o.data.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
assert flags=={o.name:(o.hide_render,o.hide_viewport,o.hide_get()) for o in bpy.context.scene.objects}
for n,w in world.items():assert gk.matrix_error(bpy.data.objects[n].matrix_world,w)<1e-6,n
for n,g in mats.items():assert graph(bpy.data.materials[n])==g,n
for n,b in bindings.items():assert [s.material.name if s.material else None for s in bpy.data.objects[n].material_slots]==b,n
assert topo==([list(f.vertices) for f in ob.data.polygons],[f.material_index for f in ob.data.polygons])
assert uvs==[[list(v.uv) for v in l.data] for l in ob.data.uv_layers]
assert groups==[g.name for g in ob.vertex_groups] and weights==[[(g.group,g.weight) for g in v.groups] for v in ob.data.vertices]
for i,v in enumerate(ob.data.vertices):
 if i not in ids:assert (v.co-oldco[i]).length<1e-8,i
 else:assert v.co.y<=oldco[i].y+1e-7 and v.co.z>=oldco[i].z-1e-7,i
# Changed normal spaces are bounded to the adjoining toe vertex fans.
normal_vertices={v for f in ob.data.polygons if any(i in ids for i in f.vertices) for v in f.vertices}
affected_loops={l.index for l in ob.data.loops if l.vertex_index in normal_vertices};assert affected_loops==set(m['affected_normal_loops'])
for i,v in enumerate(ob.data.attributes['custom_normal'].data):
 if i not in affected_loops:assert tuple(v.value)==encoded_normals[i],i
normal_error=max((n.vector-oldnorm[i]).length for i,n in enumerate(ob.data.corner_normals) if i not in affected_loops)
assert normal_error<.001,normal_error
after,aco,atris=contact(ob);assert np.array_equal(btris,atris)
for n,count in after.items():assert count<=before[n],(n,before[n],count)
triids=[i for i,t in enumerate(atris) if all(int(v) in eligible for v in t) and any(int(v) in ids for v in t)]
def areas(co,tris):return np.linalg.norm(np.cross(co[tris[:,1]]-co[tris[:,0]],co[tris[:,2]]-co[tris[:,0]]),axis=1)*.5
a0=areas(bco,btris)[triids];a1=areas(aco,atris)[triids];nondeg=a0>1e-10;ratios=a1[nondeg]/a0[nondeg];assert ratios.min()>.05
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];controls.validate(rig,json.loads(rig['mameluke_left_arm_r19']))
out={'candidate_sha256':m['candidate_sha256'],'saved_scene_reopened':True,'untouched_meshes_uvs_weights_preserved':len(geo)-1,'changed_toe_vertices':len(ids),'source_topology_uvs_skin_weights_materials_exact':True,'unselected_coordinates_exact':True,'unaffected_normal_max_error':normal_error,'rig_pose_rest_native_arm_guard_unchanged':True,'material_graphs_exact':len(mats),'transforms_exact':len(world),'toe_contact_triangle_pairs_before':before,'toe_contact_triangle_pairs_after':after,'evaluated_toe_triangles':len(triids),'minimum_nondegenerate_triangle_area_ratio':float(ratios.min()),'scope':'Static equipped toe geometry and surface crossing comparisons only. Full gait/attack clearance and author shape approval pending.'}
(H/'verified.json').write_text(json.dumps(out,indent=2));print('## R22 verification',json.dumps(out),flush=True)
