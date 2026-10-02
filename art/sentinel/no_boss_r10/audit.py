import sys,json,collections
from pathlib import Path
import bpy
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
import boss_common as c
def material(mat):
    return {'diffuse':list(mat.diffuse_color),'nodes':[(n.name,n.type,[(i.name,list(i.default_value) if hasattr(i.default_value,'__len__') else i.default_value) for i in n.inputs if hasattr(i,'default_value')],n.image.name if n.type=='TEX_IMAGE' and n.image else None) for n in mat.node_tree.nodes] if mat.use_nodes else [],'links':[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in mat.node_tree.links] if mat.use_nodes else []}
def snapshot():
    rig=bpy.data.objects[c.h.base.RIG];c.h.carry.b1.ac.play(rig,bpy.data.actions[c.r9.r8.r6.ACTION]);bpy.context.scene.frame_set(1)
    return {'meshes':{o.name:c.h.base.digest(c.h.base.mesh_state(o)) for o in bpy.data.objects if o.type=='MESH' and o.name not in [c.BOSS,c.r9.WOOD]},'actions':c.h.base.action_digest(),'rest':{b.name:[list(map(list,b.matrix_local)),b.parent.name if b.parent else None] for b in rig.data.bones},'pose':{p.name:list(map(list,p.matrix_basis)) for p in rig.pose.bones},'materials':{m.name:material(m) for m in bpy.data.materials}}
bpy.ops.wm.open_mainfile(filepath=str(c.r9.CANDIDATE));before=snapshot();old=c.h.base.mesh_state(bpy.data.objects[c.r9.WOOD]);loop=c.inner_loop(bpy.data.objects[c.r9.WOOD].data)
bpy.ops.wm.open_mainfile(filepath=str(c.CANDIDATE));after=snapshot();o=bpy.data.objects[c.r9.WOOD];new=c.h.base.mesh_state(o)
checks={k:before[k]==after[k] for k in before}
checks['boss_object_removed']=c.BOSS not in bpy.data.objects
checks['original_board_vertices_exact']=new['co'][:len(old['co'])]==old['co']
checks['original_board_faces_exact']=new['faces'][:len(old['faces'])]==old['faces']
checks['original_board_uv_loops_exact']=all(b[:len(a)]==a for a,b in zip(old['uv'],new['uv']))
checks['board_mount_exact']=all(new[k]==old[k] for k in ['basis','inverse','bone','groups'])
counts=collections.Counter()
for p in o.data.polygons:
    for a,b in zip(p.vertices,list(p.vertices[1:])+[p.vertices[0]]):counts[tuple(sorted((a,b)))]+=1
checks['front_center_boundary_closed']=all(counts[tuple(sorted((a,b)))]==2 for a,b in zip(loop,loop[1:]+loop[:1]))
added=o.data.polygons[len(old['faces']):];paint_index=o.data.materials.find(c.r9.PAINT)
checks['new_cap_uses_paint_and_positive_front_normals']=len(added)==64 and all(p.material_index==paint_index and p.normal.z>.98 for p in added)
flags=o.data.attributes['sprite_team'].data;checks['paint_region_178_faces']=sum(v.value>.5 for v in flags)==178 and all(flags[p.index].value==1 for p in added)
manifest=json.loads((c.HERE/'manifest.json').read_text());checks['candidate_hash']=c.h.base.sha(c.CANDIDATE)==manifest['candidate_sha256'];checks['baseline_hash']=c.h.base.sha(c.r9.CANDIDATE)==manifest['baseline_sha256']
# Evaluate only newly connected cap triangles against adjacent external parts.
rig,cam=c.setup_after();o=bpy.data.objects[c.r9.WOOD]
def tree(obj,first=0):
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles()
    faces=[tuple(t.vertices) for t in me.loop_triangles if t.polygon_index>=first];assert faces
    tr=BVHTree.FromPolygons([ev.matrix_world@v.co for v in me.vertices],faces,all_triangles=True);ev.to_mesh_clear();return tr
cap=tree(o,len(old['faces']));pairs={}
for name in [c.r9.r8.PREFIX+'VikingShieldHandle_Circle.003','Male_Peasant_Body','Byzantine_Quilted_Cuirass','Male_Peasant_Arms','Look2_Helmet_Skirt','Sentinel_Hip_Quiver','Hip_Quiver_Strap']:
    pairs[name]=len(cap.overlap(tree(bpy.data.objects[name])))
checks['new_cap_selected_static_contacts_clear']=not any(pairs.values())
report={'checks':checks,'removed_boss':{'vertices':219,'faces':386},'original_board':{'vertices':178,'faces':228},'new_cap':{'vertices':33,'faces':64,'welded_inner_edges':32},'painted_faces':178,'cap_surface_triangle_pairs':pairs,'coverage':'Fresh-saved standing frame 1. Original surrounding board vertices/faces/UV loops and mount exact; all other meshes, original materials, pose/fingers, rest rig/actions unchanged. Central metal object removed; connected front center cap closes 32 inner edges. Original rear opening/grip and outer boundaries under rim retained; no whole-board watertightness claim. Cap/selected external surface intersections clear. Motion unverified. R9 team finish accepted; R10 boss removal author review pending.'}
(c.HERE/'audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True);assert all(checks.values())
