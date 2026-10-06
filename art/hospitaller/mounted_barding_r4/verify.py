"""Fresh-open construction checks; numeric checks are not author approval."""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

source,candidate,report = [Path(p) for p in sys.argv[sys.argv.index('--')+1:][:3]]
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()

def open_file(p):
    bpy.ops.wm.open_mainfile(filepath=str(p))
    for o in bpy.context.scene.objects:
        if not o.hide_render:
            o.hide_viewport=False
            o.hide_set(False)
    bpy.context.view_layer.update()

def snapshot():
    meshes,rigs,worlds = {},{},{}
    for o in bpy.context.scene.objects:
        if o.type=='MESH':
            chunks = [np.array([v.co[:] for v in o.data.vertices],np.float32).tobytes(),
                      np.array([l.vertex_index for l in o.data.loops],np.int32).tobytes()]
            for uv in o.data.uv_layers:
                chunks.extend((uv.name.encode(),np.array([v.uv[:] for v in uv.data],np.float32).tobytes()))
            chunks.append(json.dumps([[(g.group,g.weight) for g in v.groups] for v in o.data.vertices]).encode())
            meshes[o.name]=hashlib.sha256(b''.join(chunks)).hexdigest()
            worlds[o.name]=np.array(o.matrix_world)
        if o.type=='ARMATURE':
            rigs[o.name]={b.name:[np.array(b.matrix),np.array(b.bone.matrix_local),np.array(b.scale)] for b in o.pose.bones}
    return meshes,rigs,worlds

def tree(o):
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me=e.to_mesh()
    me.calc_loop_triangles()
    result=BVHTree.FromPolygons([e.matrix_world@v.co for v in me.vertices],
                              [tuple(t.vertices) for t in me.loop_triangles],all_triangles=True)
    e.to_mesh_clear()
    return result

open_file(source)
old,old_rigs,old_worlds=snapshot()
open_file(candidate)
new,new_rigs,new_worlds=snapshot()
assert all(new[n]==v for n,v in old.items())
rig_delta=max(float(abs(a-b).max()) for n,bs in old_rigs.items() for name,vs in bs.items()
              for a,b in zip(vs,new_rigs[n][name]))
world_delta=max(float(abs(m-new_worlds[n]).max()) for n,m in old_worlds.items())
print('PROTECTION',rig_delta,world_delta,
      {n:float(abs(m-new_worlds[n]).max()) for n,m in old_worlds.items() if float(abs(m-new_worlds[n]).max())>0},flush=True)
assert rig_delta==0
assert world_delta<1e-6, 'Hidden bone-parented checkpoints may round by one float32 ulp, not move visibly'
o=bpy.data.objects['Crusader R4 | sewn neck and split forepart']
me=o.data
ec=Counter(tuple(sorted((a,b))) for f in me.polygons for a,b in zip(list(f.vertices),list(f.vertices)[1:]+list(f.vertices)[:1]))
adj=[set() for v in me.vertices]
for a,b in ec:
    adj[a].add(b)
    adj[b].add(a)
seen=set()
components=[]
for i in range(len(adj)):
    if i in seen:continue
    stack=[i];seen.add(i);size=0
    while stack:
        j=stack.pop();size+=1
        for k in adj[j]:
            if k not in seen:stack.append(k);seen.add(k)
    components.append(size)
receipt=json.loads((candidate.parent/'build_receipt.json').read_text())
pairs=receipt['split_pairs']
assert all(tuple(sorted(p)) not in ec for p in pairs)
gap=[(me.vertices[a].co-me.vertices[b].co).length for a,b in pairs]
seam=receipt['body_ring_ids'][0]
seam_edges=[ec[tuple(sorted((a,b)))] for a,b in zip(seam,seam[1:]+seam[:1])]
assert all(n==2 for n in seam_edges)
assert len(components)==1 and not any(n>2 for n in ec.values())
bone_ids={g.index for g in o.vertex_groups if g.name in bpy.data.objects['AnimalArmature'].pose.bones}
sums=[sum(g.weight for g in v.groups if g.group in bone_ids) for v in me.vertices]
cloth_tree=tree(o)
contacts={name:len(cloth_tree.overlap(tree(bpy.data.objects[name]))) for name in
          ['Kenchoo_Body_CC0_Gaits_PROOF','Crusader R3 | poll brow cheek cloth hood',
           'Crusader R4 | split implied mail hem','Crusader R3 | cloth-cleared bridle 02']}
if 'Crusader R4 | forepart-cleared straps' in bpy.data.objects:
    name='Crusader R4 | forepart-cleared straps'
    contacts[name]=len(cloth_tree.overlap(tree(bpy.data.objects[name])))
e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());em=e.to_mesh();em.calc_loop_triangles()
contact_bounds={}
for name in contacts:
    indices=sorted({a for a,b in cloth_tree.overlap(tree(bpy.data.objects[name]))})
    centers=np.array([list(sum((e.matrix_world@em.vertices[i].co for i in em.loop_triangles[j].vertices),Vector())/3) for j in indices])
    contact_bounds[name]=None if not len(centers) else {'minimum':centers.min(0).tolist(),'maximum':centers.max(0).tolist()}
e.to_mesh_clear()
slit_rays=[]
for z in (.55,.70,.85,.95):
    hits=cloth_tree.ray_cast((0,-1.6,z),(0,1,0),.8)
    slit_rays.append({'height_m':z,'hit':None if hits[0] is None else list(hits[0])})
result={'state':'PROPOSED','source_sha256':sha(source),'candidate_sha256':sha(candidate),
        'original_meshes_exact':len(old),'original_rig_rest_pose_scale_max_delta':rig_delta,
        'original_mesh_world_max_delta':world_delta,'connected_components':components,
        'nonmanifold_edges':sum(n>2 for n in ec.values()),'shared_seam_edges':len(seam_edges),
        'seam_face_incidence_min_max':[min(seam_edges),max(seam_edges)],
        'free_edge_pairs':len(pairs),'cross_split_edges':0,'rest_gap_min_max_m':[min(gap),max(gap)],
        'bone_weight_min_max':[min(sums),max(sums)],'unweighted_vertices':sum(w<.99 for w in sums),
        'triangle_contacts':contacts,'contact_bounds':contact_bounds,'front_slit_rays':slit_rays,
        'cloth_enabled':any(m.type=='CLOTH' and m.show_render for m in o.modifiers),
        'limitations':'Static surface/contact and construction only; hood seam and tack contacts not a complete fit certificate; gait simulation separate.'}
report.write_text(json.dumps(result,indent=2))
print(json.dumps(result),flush=True)
