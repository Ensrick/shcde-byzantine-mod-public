"""Reopened geometry, original rig/equipment, actual gap and contact checks."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/saddle_gap_r5'
sys.path[:0]=[str(HERE),str(R/'art/cataphract/candidates/varangian_barding_r4'),str(R/'art/tools')]
import split,pattern,gear_kit as gk
record=json.loads((OUT/'manifest.json').read_text());spec=record['contract'];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(R/record['scene'])==record['sha256'] and sha(R/spec['source'])==spec['source_sha256']
error=lambda a,b:max(abs(x-y) for aa,bb in zip(a,b) for x,y in zip(aa,bb))
for n,h in record['protected_geometry'].items():assert pattern.geometry(bpy.data.objects[n])==h,n
for n,state in record['protected_states'].items():
 ob=bpy.data.objects[n];assert error(state['basis'],ob.matrix_basis)<3e-6,n
 assert error(state['parent_inverse'],ob.matrix_parent_inverse)<3e-6,n
 assert (ob.parent.name if ob.parent else None)==state['parent'] and ob.parent_type==state['parent_type'] and ob.parent_bone==state['parent_bone'],n
 assert [list((m.name,m.type,m.show_render,m.show_viewport)) for m in ob.modifiers]==state['modifiers'],n
 if n==spec['original_body']:assert ob.hide_render
 else:assert ob.hide_render==state['hide_render'],n
 if ob.type=='MESH':assert [{'link':s.link,'material':s.material.name if s.material else None} for s in ob.material_slots]==state['materials'],n
for oname,bones in record['protected_poses'].items():
 for n,m in bones.items():assert error(m,bpy.data.objects[oname].pose.bones[n].matrix_basis)<3e-6,(oname,n)
for oname,bones in record['protected_rest_matrices'].items():
 for n,m in bones.items():assert error(m,bpy.data.objects[oname].data.bones[n].matrix_local)<3e-6,(oname,n)
old=bpy.data.objects[spec['original_body']]
old_group_names=[g.name for g in old.vertex_groups]
old_weights=[[(g.group,g.weight) for g in v.groups] for v in old.data.vertices]
old_uvs={l.name:np.array([list(x.uv) for x in l.data]) for l in old.data.uv_layers}
report={'source_unchanged':True,'original_meshes_preserved':len(record['protected_geometry']),
 'all_original_rig_poses_binds_equipment_materials_preserved':True,'sections':{},'contacts':{}}
blockers=['Kenchoo_Body_CC0_Gaits_PROOF','BR_Tack','Cataphract_Varangian_Torso_R1',
 'Cataphract_Varangian_Bracers_Greaves_Boots_R2','Cataphract_Varangian_Gloved_Hands_R2','Cataphract_Native_Cloth_Cloak_R1']
trees={n:gk.world_bvh(bpy.data.objects[n]) for n in blockers};section_bounds=[]
for info in record['sections']:
 ob=bpy.data.objects[info['name']];assert not ob.hide_render
 assert ob.data!=old.data and len(ob.data.vertices)==len(old.data.vertices)
 assert np.array_equal([list(v.co) for v in ob.data.vertices],[list(v.co) for v in old.data.vertices])
 assert [list(p.vertices) for p in ob.data.polygons]==[list(p.vertices) for p in old.data.polygons]
 assert [g.name for g in ob.vertex_groups][:len(old_group_names)]==old_group_names
 assert [[(g.group,g.weight) for g in v.groups if g.group<len(old_group_names)] for v in ob.data.vertices]==old_weights
 for l in ob.data.uv_layers:assert np.array_equal([list(x.uv) for x in l.data],old_uvs[l.name])
 assert ob.modifiers[0].type=='MASK' and ob.modifiers[0].vertex_group==info['group']
 assert [list((m.name,m.type,m.show_render,m.show_viewport)) for m in list(ob.modifiers)[1:]]==record['protected_states'][old.name]['modifiers']
 assert [{'link':s.link,'material':s.material.name if s.material else None} for s in ob.material_slots]==record['protected_states'][old.name]['materials']
 co,tris=gk.world_mesh(ob);used=np.unique(tris);assert len(used)>500 and len(tris)>500
 q=co[used];front=info['name']==spec['front'];limit=spec['gap_Y_bounds_m'][0 if front else 1]
 assert (q[:,1].max()<limit+.008 if front else q[:,1].min()>limit-.008)
 section_bounds.append((float(q[:,1].min()),float(q[:,1].max())))
 tree=BVHTree.FromPolygons(co.tolist(),tris.tolist(),all_triangles=True)
 contacts={n:len(tree.overlap(t)) for n,t in trees.items()}
 # Report existing/local contacts explicitly instead of relabeling a broad
 # incomplete inherited outfit check as whole-model success.
 assert contacts['Kenchoo_Body_CC0_Gaits_PROOF']==0,(ob.name,contacts)
 assert contacts['BR_Tack']==0,(ob.name,contacts)
 report['contacts'][ob.name]=contacts
 report['sections'][ob.name]={'retained_source_vertices_UVs_weights':True,'used_vertices':len(used),
  'triangles':len(tris),'Y_bounds_m':section_bounds[-1],'rest_selection_vertices':info['selection_vertices']}
report['actual_body_armor_gap_m']=section_bounds[1][0]-section_bounds[0][1];assert report['actual_body_armor_gap_m']>.65
report['saddle_blanket_inside_gap']=section_bounds[0][1]<-.59 and section_bounds[1][0]>.03
assert report['saddle_blanket_inside_gap']
report['zero_skin_and_tack_intersections']=True
# Existing visible geometry outside the specifically replaced body armor is
# measured against the immutable source, not assumed preserved by base hashes.
visible={o.name:gk.world_mesh(o)[0] for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render and o.name not in (spec['front'],spec['hind'])}
bpy.ops.wm.open_mainfile(filepath=str(R/spec['source']));drifts={}
for n,co in visible.items():
 before=gk.world_mesh(bpy.data.objects[n])[0];assert co.shape==before.shape
 delta=float(abs(co-before).max());assert delta<3e-6,(n,delta);drifts[n]=delta
report['unchanged_visible_geometry_max_drift_m']=max(drifts.values())
report['unchanged_visible_meshes']=len(drifts);report['coverage']=spec['coverage'];report['author_review']='pending';report['installed']=False
assert sha(R/record['scene'])==record['sha256'] and sha(R/spec['source'])==spec['source_sha256']
(OUT/'saved_checks.json').write_text(json.dumps(report,indent=2))
print('## saved saddle gap checks',json.dumps(report),flush=True)
