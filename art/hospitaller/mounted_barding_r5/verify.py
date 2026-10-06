"""Fresh-open preservation, neckline topology and static fit checks."""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

source,candidate,report=map(Path,sys.argv[sys.argv.index('--')+1:][:3])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def snapshot(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    for o in bpy.context.scene.objects:
        if not o.hide_render:
            o.hide_viewport=False
            o.hide_set(False)
    bpy.context.view_layer.update()
    meshes,rigs,worlds={}, {}, {}
    for o in bpy.context.scene.objects:
        if o.type=='MESH':
            chunks=[np.array([v.co[:] for v in o.data.vertices],np.float32).tobytes(),
                    np.array([l.vertex_index for l in o.data.loops],np.int32).tobytes(),
                    json.dumps([[(g.group,g.weight) for g in v.groups] for v in o.data.vertices]).encode()]
            for uv in o.data.uv_layers:
                chunks.extend((uv.name.encode(),np.array([d.uv[:] for d in uv.data],np.float32).tobytes()))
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

old,old_rigs,old_worlds=snapshot(source)
new,new_rigs,new_worlds=snapshot(candidate)
assert all(new[n]==v for n,v in old.items()), 'Original geometry/UV/weights changed'
rd=max(float(abs(a-b).max()) for n,bs in old_rigs.items() for name,vs in bs.items()
       for a,b in zip(vs,new_rigs[n][name]))
wd=max(float(abs(a-new_worlds[n]).max()) for n,a in old_worlds.items())
assert rd==0 and wd<1e-6
r=json.loads((candidate.parent/'build_receipt.json').read_text())
o=bpy.data.objects[r['new_object']]
me=o.data
ec=Counter(tuple(sorted((a,b))) for f in me.polygons for a,b in
           zip(list(f.vertices),list(f.vertices)[1:]+list(f.vertices)[:1]))
adj=[set() for _ in me.vertices]
for a,b in ec:
    adj[a].add(b)
    adj[b].add(a)
seen=set()
components=[]
for i in range(len(adj)):
    if i in seen:
        continue
    stack=[i]
    seen.add(i)
    count=0
    while stack:
        j=stack.pop()
        count+=1
        for k in adj[j]:
            if k not in seen:
                stack.append(k)
                seen.add(k)
    components.append(count)
assert len(components)==1 and not any(v>2 for v in ec.values())
all_pairs=r['closed_seam_pairs']+r['lower_split_pairs']
bridges=sum(tuple(sorted(pair)) in ec for pair in all_pairs)
assert bridges==0
closed_gaps=[(me.vertices[a].co-me.vertices[b].co).length for a,b in r['closed_seam_pairs']]
lower_gaps=[(me.vertices[a].co-me.vertices[b].co).length for a,b in r['lower_split_pairs']]
ids={g.index for g in o.vertex_groups if g.name in bpy.data.objects['AnimalArmature'].pose.bones}
sums=[sum(g.weight for g in v.groups if g.group in ids) for v in me.vertices]
assert min(sums)>.999
cloth=tree(o)
targets=['Kenchoo_Body_CC0_Gaits_PROOF','Crusader R5 | close split mail hem',
         'Crusader R5 | plain head cloth hood','Crusader R5 | retained neck and breast tack',
         'Crusader R5 | five ventral neck clasps']
contacts={n:len(cloth.overlap(tree(bpy.data.objects[n]))) for n in targets}
row_proof=[]
for index in (12,16,24,32):
    pts=np.array([me.vertices[i].co[:] for i in r['body_ring_ids'][index]])
    row_proof.append({'row':index,'max_abs_x_m':float(abs(pts[:,0]).max()),
                      'front_y_m':float(pts[48,1])})
hood=bpy.data.objects['Crusader R5 | plain head cloth hood']
assert all(tuple(d.uv)==(-2,-2) for d in hood.data.uv_layers['Emblem UV'].data)
head_source=bpy.data.objects['Crusader R3 | poll brow cheek cloth hood']
assert len(hood.data.vertices)==len(head_source.data.vertices)
assert all(a.co==b.co for a,b in zip(hood.data.vertices,head_source.data.vertices))
def vertex_records(mesh):
    return Counter((tuple(v.co),tuple((g.group,g.weight) for g in v.groups)) for v in mesh.vertices)
tack_source=vertex_records(bpy.data.objects['Crusader R4 | forepart-cleared straps'].data)
tack_new=vertex_records(bpy.data.objects['Crusader R5 | retained neck and breast tack'].data)
assert not (tack_new-tack_source), 'Retained bridle/rein/girth vertices or weights changed'
removed_tack=sum((tack_source-tack_new).values())
assert removed_tack==476
slit_rays=[{'z':z,'hit':None if (p:=cloth.ray_cast((0,-1.6,z),(0,1,0),.8)[0]) is None else list(p)}
           for z in (.55,.7,.85)]
result={'state':'PROPOSED','source_sha256':sha(source),'candidate_sha256':sha(candidate),
        'source_meshes_exact':len(old),'rig_rest_pose_scale_delta':rd,'source_world_max_delta_m':wd,
        'connected_components':components,'nonmanifold_edges':sum(v>2 for v in ec.values()),
        'cross_seam_edges':bridges,'closed_seam_pair_count':len(closed_gaps),
        'closed_seam_gap_min_max_m':[min(closed_gaps),max(closed_gaps)],
        'free_lower_pair_count':len(lower_gaps),'lower_gap_min_max_m':[min(lower_gaps),max(lower_gaps)],
        'bone_weight_min_max':[min(sums),max(sums)],'unweighted_vertices':sum(w<.99 for w in sums),
        'clasp_count':r['clasp_count'],'head_emblem_uv_disabled':True,
        'hood_geometry_exact':len(hood.data.vertices),'retained_tack_vertex_weights_exact':sum(tack_new.values()),
        'covered_tack_vertices_masked':removed_tack,
        'triangle_contacts':contacts,'forepart_profile':row_proof,'lower_split_rays':slit_rays,
        'live_cloth_enabled':any(m.type=='CLOTH' and m.show_render for m in o.modifiers),
        'limitations':'Static fitting only; surface pairs do not detect full containment. Hood join and tack contacts recorded independently. Clasps are skin-bound, not a verified native cloth closure or motion bake.'}
report.write_text(json.dumps(result,indent=2))
print(json.dumps(result),flush=True)
