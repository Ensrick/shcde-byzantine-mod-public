"""Bounded3D rest-only correction; never projects solved/displayed motion.

All120 original goals stay exact. Move only free mantle points, at most3cm.
Refuse any residual whole-garment/body contact or new initial fixed geometry.
Original scene is read-only; output is a separate proposed physical rest shape.
"""
import bpy,json,sys,hashlib,numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
directory=Path(sys.argv[-1]);assert not directory.exists();directory.mkdir(parents=True)
cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];cl=next(m for m in cloth.modifiers if m.type=='CLOTH');group=cloth.vertex_groups[cl.settings.vertex_group_mass]
pins={v.index for v in cloth.data.vertices for g in v.groups if g.group==group.index and g.weight>0};assert len(pins)==120
for ob in bpy.context.scene.objects:
    for m in ob.modifiers:
        if m.type=='CLOTH':m.show_viewport=False
bpy.context.scene.frame_set(120);bpy.context.view_layer.update();original,tri=gk.world_mesh(cloth);q=original.copy()
bodies=[]
for ob in bpy.context.scene.objects:
    if ob.type!='MESH' or ob.hide_render or ob==cloth or 'Cloak' in ob.name or 'cloak' in ob.name or 'Cloth' in ob.name:continue
    vertices,faces=gk.world_mesh(ob)
    if len(faces):bodies.append((ob.name,gk.world_bvh(ob)))
edges=[tuple(e.vertices) for e in cloth.data.edges];neighbours={i:set() for i in range(len(q))}
for a,b in edges:neighbours[a].add(b);neighbours[b].add(a)
history=[];success=False
for iteration in range(120):
    tree=BVHTree.FromPolygons(q.tolist(),tri.tolist(),all_triangles=True);bad={name:tree.overlap(body) for name,body in bodies};bad={name:pairs for name,pairs in bad.items() if pairs}
    history.append(dict(iteration=iteration,crossings={n:len(p) for n,p in bad.items()}))
    if not bad:success=True;break
    delta=np.zeros_like(q);weights=np.zeros(len(q))
    for name,body in bodies:
        if name not in bad:continue
        for index in sorted({i for i,j in bad[name]}):
            face=tri[index];center=q[face].mean(0);near,normal,_,distance=body.find_nearest(Vector(center))
            assert near is not None
            move=np.array(near)+np.array(normal)*.008-center
            length=np.linalg.norm(move)
            if length>.004:move*=.004/length
            free=[int(i) for i in face if int(i) not in pins and int(i)<1491]
            assert free,('Contact triangle has no permitted free mantle point',name,face.tolist())
            for i in free:
                delta[i]+=move;weights[i]+=1
                for j in neighbours[i]:
                    if j not in pins and j<1491:delta[j]+=move*.15;weights[j]+=.3
    mask=weights>0;q[mask]+=delta[mask]/weights[mask,None]
    assert np.array_equal(q[list(pins)],original[list(pins)])
    maximum=float(np.linalg.norm(q-original,axis=1).max())
    if maximum>.03:
        history.append(dict(stopped='Bounded3cm rest correction exceeded',maximum_displacement_m=maximum));break
    if iteration%10==0:print('## Rest fit',iteration,'contact pairs',sum(len(p) for p in bad.values()),'max',maximum,flush=True)
np.savez_compressed(directory/'rest_fit.npz',positions=q,original=original,triangles=tri,pins=np.array(sorted(pins)))
result=dict(source_setup_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),pass_raw_rest=success,
    maximum_displacement_m=float(np.linalg.norm(q-original,axis=1).max()),fixed_points_exact=np.array_equal(q[list(pins)],original[list(pins)]),
    history=history,scope='Read-only bounded3D fit of unsimulated rest mantle, exact120 anchors and lower cape retained. Raw triangle contacts only; shell margin, self-contact, visual fit and full native death still require separate checks. No raw/display animation projection or source save.')
(directory/'rest_fit.json').write_text(json.dumps(result,indent=2));print('## Rest fit complete',success,result['maximum_displacement_m'],flush=True)
