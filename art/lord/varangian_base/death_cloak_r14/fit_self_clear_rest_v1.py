"""Bounded initial-cloth fitting: preserve rigid43 supports and all source assets.

This changes unsimulated free fabric only. No solved frame correction.
"""
import bpy,sys,json,itertools,hashlib,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
out=Path(sys.argv[-1]);assert not out.exists();out.mkdir(parents=True)
cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth']
for modifier in cloth.modifiers:
    if modifier.type=='CLOTH':modifier.show_viewport=False
bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
q,t=gk.world_mesh(cloth);initial=q.copy()
assert len(q)==2754
cl=next(m for m in cloth.modifiers if m.type=='CLOTH')
group=cloth.vertex_groups[cl.settings.vertex_group_mass]
fixed={v.index for v in cloth.data.vertices for g in v.groups if g.group==group.index and g.weight>0}
assert len(fixed)==43
neighbors=[set() for _ in q]
for e in cloth.data.edges:
    a,b=e.vertices;neighbors[a].add(b);neighbors[b].add(a)
body=[]
for ob in bpy.context.scene.objects:
    if ob.type!='MESH' or ob.hide_render or ob==cloth or 'Cloak' in ob.name or 'Cloth' in ob.name:continue
    _,faces=gk.world_mesh(ob)
    if len(faces):body.append((ob.name,gk.world_bvh(ob)))
body.append(('R14 thin helmet guard',gk.world_bvh(bpy.data.objects['R14 thin helmet guard'])))
probe=bpy.data.objects.new('R14 read-only initial shell probe',cloth.data.copy());bpy.context.scene.collection.objects.link(probe)
probe.shape_key_clear();shell=probe.modifiers.new('Actual2mm garment shell','SOLIDIFY');shell.thickness=.002;shell.offset=0
def self_pairs(points):
    tree=BVHTree.FromPolygons(points.tolist(),t.tolist(),all_triangles=True)
    return sorted({(a,b) for a,b in tree.overlap(tree) if a<b and not(set(t[a])&set(t[b]))})
def shell_contacts(points):
    probe.data.vertices.foreach_set('co',points.ravel());probe.data.update();bpy.context.view_layer.update()
    tree=gk.world_bvh(probe)
    return {name:len(pairs) for name,bvh in body if (pairs:=tree.overlap(bvh))}
initial_pairs=self_pairs(q);initial_contacts=shell_contacts(q)
assert initial_pairs and not initial_contacts,(initial_pairs,initial_contacts)
directions=[np.array(d,dtype=float)/np.linalg.norm(d) for d in itertools.product([-1,0,1],repeat=3) if any(d)]
history=[]
for iteration in range(12):
    bad=self_pairs(q)
    if not bad:break
    best=None
    for a,b in bad:
        for face_id in [a,b]:
            seed={int(i) for i in t[face_id] if int(i) not in fixed and (int(i)<1491 or int(i)>=2580)}
            if not seed:continue
            weights=np.zeros(len(q));weights[list(seed)]=1
            region=set(seed)
            for value in [.5,.15]:
                added={j for i in region for j in neighbors[i]}-region
                added={j for j in added if j not in fixed and (j<1491 or j>=2580)}
                weights[list(added)]=value;region|=added
            normal=np.cross(q[t[face_id][1]]-q[t[face_id][0]],q[t[face_id][2]]-q[t[face_id][0]])
            norm=np.linalg.norm(normal)
            choices=directions+([normal/norm,-normal/norm] if norm>1e-12 else [])
            for magnitude in [.001,.002,.004,.006,.010]:
                for direction in choices:
                    points=q+weights[:,None]*direction*magnitude
                    if np.linalg.norm(points-initial,axis=1).max()>.010:continue
                    found=self_pairs(points)
                    if len(found)>=len(bad) or (best is not None and len(found)>=best[0]):continue
                    contacts=shell_contacts(points)
                    if contacts:continue
                    best=(len(found),points,dict(iteration=iteration,face=face_id,direction=direction.tolist(),magnitude=magnitude,remaining_pairs=len(found)))
                    if not found:break
                if best is not None and best[0]==0:break
            if best is not None and best[0]==0:break
        if best is not None and best[0]==0:break
    if best is None:break
    _,q,row=best;history.append(row)
    print('## Starting self-fit',iteration,'remaining',best[0],flush=True)
remaining=self_pairs(q);contacts=shell_contacts(q)
assert np.array_equal(q[list(fixed)],initial[list(fixed)]) and np.array_equal(q[1491:2580],initial[1491:2580])
record=dict(pass_input=not remaining and not contacts,initial_pairs=len(initial_pairs),remaining_pairs=remaining,shell_contacts=contacts,
    fixed43_exact=True,lower_cape_exact=True,maximum_free_displacement_m=float(np.linalg.norm(q-initial,axis=1).max()),history=history,
    source_setup_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
    scope='Read-only bounded10mm free initial-cloth correction against actual self-intersections and full actual2mm shell/body/gear/proxy contacts. No source scene changes or simulated-frame editing; does not establish full cloth motion.')
np.savez_compressed(out/'rest_self_fit.npz',positions=q,initial=initial,triangles=t,fixed=np.array(sorted(fixed)))
(out/'rest_self_fit.json').write_text(json.dumps(record,indent=2))
print('## Starting self-fit verdict',record['pass_input'],flush=True)
