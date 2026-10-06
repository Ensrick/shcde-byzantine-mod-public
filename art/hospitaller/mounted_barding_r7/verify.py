"""Fresh-open preservation, connected-wrap, tail aperture and static contact checks."""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

source,candidate,report=map(Path,sys.argv[sys.argv.index('--')+1:][:3])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def data(o):
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me=e.to_mesh()
    me.calc_loop_triangles()
    p=[e.matrix_world@v.co for v in me.vertices]
    fs=[tuple(t.vertices) for t in me.loop_triangles]
    e.to_mesh_clear()
    return p,fs
def snapshot(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    for o in bpy.context.scene.objects:
        if not o.hide_render:
            o.hide_viewport=False
            o.hide_set(False)
    bpy.context.view_layer.update()
    meshes,worlds,rigs,visible={},{},{},{}
    for o in bpy.context.scene.objects:
        if o.type=='MESH':
            chunks=[np.array([v.co[:] for v in o.data.vertices],np.float32).tobytes(),
                    np.array([l.vertex_index for l in o.data.loops],np.int32).tobytes(),
                    json.dumps([[(g.group,g.weight) for g in v.groups] for v in o.data.vertices]).encode()]
            for uv in o.data.uv_layers:
                chunks.extend((uv.name.encode(),np.array([d.uv[:] for d in uv.data],np.float32).tobytes()))
            meshes[o.name]=hashlib.sha256(b''.join(chunks)).hexdigest()
            worlds[o.name]=np.array(o.matrix_world)
            if not o.hide_render:
                visible[o.name]=data(o)
        if o.type=='ARMATURE':
            rigs[o.name]={b.name:[np.array(b.matrix),np.array(b.bone.matrix_local),np.array(b.scale)]
                          for b in o.pose.bones}
    return meshes,worlds,rigs,visible

old,ow,orr,ov=snapshot(source)
new,nw,nrr,nv=snapshot(candidate)
assert all(new[n]==v for n,v in old.items())
wd=max(float(abs(m-nw[n]).max()) for n,m in ow.items())
rd=max(float(abs(a-b).max()) for n,bs in orr.items() for name,values in bs.items()
       for a,b in zip(values,nrr[n][name]))
assert wd<1e-6 and rd==0
r=json.loads((candidate.parent/'build_receipt.json').read_text())
names=r['new_objects']
protected={n:d for n,d in ov.items() if n not in
           {'Crusader R6 | rump-fitted rear cloth','Crusader R6 | rump-fitted rear mail'}}
drift=max(max((a-b).length for a,b in zip(points,nv[n][0])) for n,(points,faces) in protected.items())
assert drift<1e-6 and all(d[1]==nv[n][1] for n,d in protected.items())
rear=bpy.data.objects[names[0]]
original=bpy.data.objects['Crusader R6 | rump-fitted rear cloth']
raw_delta=max((rear.data.vertices[i].co-v.co).length for i,v in enumerate(original.data.vertices))
assert raw_delta==0
adj={}
counts=Counter()
for f in rear.data.polygons:
    vs=list(f.vertices)
    for a,b in zip(vs,vs[1:]+vs[:1]):
        adj.setdefault(a,set()).add(b)
        adj.setdefault(b,set()).add(a)
        counts[tuple(sorted((a,b)))]+=1
assert not any(n>2 for n in counts.values())
seen=set()
components=0
for i in adj:
    if i in seen:
        continue
    components+=1
    stack=[i]
    seen.add(i)
    while stack:
        for j in adj[stack.pop()]:
            if j not in seen:
                seen.add(j)
                stack.append(j)
assert components==1
open_pairs=[(a,b) for a,b in r['tail_lip_pairs'] if a!=b]
assert open_pairs and not any(tuple(sorted((a,b))) in counts for a,b in open_pairs)
others=['Kenchoo_Body_CC0_Gaits_PROOF','Naminoff_Gear_01','Crusader R6 | layered saddle underside']
ds={n:data(bpy.data.objects[n]) for n in names+others}
trees={n:BVHTree.FromPolygons(*d,all_triangles=True) for n,d in ds.items()}
contacts={n:{t:len(trees[n].overlap(trees[t])) for t in others} for n in names}
contacts['cloth_mail']=len(trees[names[0]].overlap(trees[names[1]]))
assert not any(n for name in names for n in contacts[name].values())
assert contacts['cloth_mail']==0
contact_bounds={}
for n in names:
    for t in others+([names[1]] if n==names[0] else []):
        pairs=trees[n].overlap(trees[t])
        ids=sorted({a for a,b in pairs})
        p=np.array([np.mean([list(ds[n][0][i]) for i in ds[n][1][j]],0) for j in ids])
        contact_bounds[n+' / '+t]=None if not len(ids) else [p.min(0).tolist(),p.max(0).tolist()]
bounds={}
for n in names:
    used=set(i for f in ds[n][1] for i in f)
    p=np.array([list(ds[n][0][i]) for i in used])
    bounds[n]=[p.min(0).tolist(),p.max(0).tolist()]
rays={}
for z in (1.31,1.28,1.26,1.20,1.10,.80,.60,.52):
    q,n,j,d=trees[names[0]].ray_cast((0,1.4,z),(0,-1,0),.90)
    rays[str(z)]=q is not None
assert all(rays[str(z)] for z in (1.31,1.28,1.26))
assert not any(rays[str(z)] for z in (1.20,1.10,.80,.60,.52))
gaps=[abs((rear.matrix_world@rear.data.vertices[a].co).x-
          (rear.matrix_world@rear.data.vertices[b].co).x) for a,b in open_pairs]
result={'state':'PROPOSED','source_sha256':sha(source),'candidate_sha256':sha(candidate),
        'source_meshes_exact':len(old),'source_world_delta_m':wd,'rig_delta':rd,
        'unrelated_visible_objects':len(protected),'unrelated_evaluated_drift_m':drift,
        'original_rear_points':len(original.data.vertices),'original_rear_point_delta_m':raw_delta,
        'connected_cloth_components':components,'edges_over_two_faces':sum(n>2 for n in counts.values()),
        'attachment_points':len(r['attachment_indices']),'open_tail_lip_pairs':len(open_pairs),
        'tail_lip_width_m':[min(gaps),max(gaps)],'center_rear_ray_hits':rays,
        'contacts':contacts,'contact_bounds':contact_bounds,'bounds':bounds,
        'limitations':'Static crossing/aperture/topology checks, not containment or motion; retained R6 accessory contacts unresolved'}
report.write_text(json.dumps(result,indent=2))
print(json.dumps(result),flush=True)
