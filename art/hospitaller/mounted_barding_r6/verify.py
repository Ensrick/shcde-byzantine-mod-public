"""Fresh-open checks for under-saddle layering and complete rest haunch coverage."""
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

def snapshot(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    for o in bpy.context.scene.objects:
        if not o.hide_render:
            o.hide_viewport=False
            o.hide_set(False)
    bpy.context.view_layer.update()
    meshes,worlds,rigs={},{},{}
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
    return meshes,worlds,rigs

def data(o):
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me=e.to_mesh()
    me.calc_loop_triangles()
    p=[e.matrix_world@v.co for v in me.vertices]
    fs=[tuple(t.vertices) for t in me.loop_triangles]
    e.to_mesh_clear()
    return p,fs

old,ow,orr=snapshot(source)
new,nw,nrr=snapshot(candidate)
assert all(new[n]==v for n,v in old.items())
wd=max(float(abs(m-nw[n]).max()) for n,m in ow.items())
rd=max(float(abs(a-b).max()) for n,bs in orr.items() for name,values in bs.items() for a,b in zip(values,nrr[n][name]))
assert wd<1e-6 and rd==0
r=json.loads((candidate.parent/'build_receipt.json').read_text())
names=r['new_objects']
others=['Kenchoo_Body_CC0_Gaits_PROOF','Naminoff_Gear_01',r['visible_saddle']]
ds={n:data(bpy.data.objects[n]) for n in names+others}
trees={n:BVHTree.FromPolygons(*d,all_triangles=True) for n,d in ds.items()}
contacts={n:{t:len(trees[n].overlap(trees[t])) for t in others} for n in names}
contacts['cloth_lining']={'front':len(trees[names[0]].overlap(trees[names[1]])),
                          'rear':len(trees[names[2]].overlap(trees[names[3]]))}
contacts['source_gear_body']={n:len(trees[n].overlap(trees[others[0]])) for n in others[1:]}
contacts['saddle_blanket']=len(trees[others[2]].overlap(trees[others[1]]))
def tree_for(name):
    return BVHTree.FromPolygons(*data(bpy.data.objects[name]),all_triangles=True)
hood=tree_for('Crusader R5 | plain head cloth hood')
tack=tree_for('Crusader R5 | retained neck and breast tack')
contacts['retained_accessories']={'hood_forepart':len(hood.overlap(trees[names[0]])),
                                  'tack_forepart':len(tack.overlap(trees[names[0]])),
                                  'tack_rear':len(tack.overlap(trees[names[2]]))}
assert not any(count for n in names for count in contacts[n].values())
assert not any(contacts['cloth_lining'].values())
assert not any(contacts['source_gear_body'].values())
contact_bounds={}
for n in names:
    for t in others:
        pairs=trees[n].overlap(trees[t])
        ids=sorted({a for a,b in pairs})
        p=np.array([np.mean([list(ds[n][0][i]) for i in ds[n][1][j]],0) for j in ids])
        contact_bounds[n+' / '+t]=None if not len(ids) else [p.min(0).tolist(),p.max(0).tolist()]
front=bpy.data.objects[names[0]]
source_front=bpy.data.objects['Crusader R5 | close forepart and clasped neck']
protected=[i for i,v in enumerate(source_front.data.vertices) if
           (source_front.matrix_world@v.co).y<=r['settings']['front_tuck_start_y_m']]
pd=max((front.data.vertices[i].co-source_front.data.vertices[i].co).length for i in protected)
assert pd==0
ec=Counter(tuple(sorted((a,b))) for f in front.data.polygons for a,b in
           zip(list(f.vertices),list(f.vertices)[1:]+list(f.vertices)[:1]))
assert not any(v>2 for v in ec.values())
rear=bpy.data.objects[names[2]]
rear_surface=ds[names[2]][0][:len(rear.data.vertices)]
horse_tree=trees[others[0]]
used=set(i for f in rear.data.polygons for i in f.vertices)
upper=[p for i,p in enumerate(rear_surface) if i in used and p.z>1.16]
distance=[horse_tree.find_nearest(p)[3] for p in upper]
extent={n:{'minimum':np.array([list(p) for p in ds[n][0]]).min(0).tolist(),
           'maximum':np.array([list(p) for p in ds[n][0]]).max(0).tolist()} for n in names}
result={'state':'PROPOSED','source_sha256':sha(source),'candidate_sha256':sha(candidate),
        'original_meshes_exact':len(old),'source_world_delta_m':wd,'rig_rest_pose_scale_delta':rd,
        'protected_front_vertices':len(protected),'protected_front_max_delta_m':pd,
        'contacts':contacts,'contact_bounds':contact_bounds,'new_bounds':extent,'rear_upper_sample_count':len(upper),
        'rear_upper_skin_distance_m':{'minimum':min(distance),'median':float(np.median(distance)),
                                    'p95':float(np.percentile(distance,95)),'maximum':max(distance)},
        'limitations':'Static surface crossings only, not full containment or a gait/cloth pass. Retained hood/tack contact and saddle/blanket overlap are reported separately, not certified.'}
report.write_text(json.dumps(result,indent=2))
print(json.dumps(result),flush=True)
