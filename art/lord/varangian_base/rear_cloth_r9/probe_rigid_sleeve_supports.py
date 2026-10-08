"""Measure a fixed convex sleeve collider in each upper-arm bone frame.

Read-only survey: no cloth solve, visible mesh edit or saved scene. A rigid
convex hull cannot develop the changing topology's self-intersections. It is
usable only if actual source surfaces stay covered and pin clearances pass.
"""
import bpy, sys, json, numpy as np, bmesh
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
P=Path(__file__).parent.parent;sys.path[:0]=[str(P),str(P.parents[1]/'tools')]
import gear_kit as gk
from closed_surface_clearance_r8h import ClosedSurfaceClearance
out=Path(sys.argv[-1]);assert not out.exists();out.mkdir(parents=True)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
cape=bpy.data.objects['Lord_R10_Native_Free_Cloak']
next(m for m in cape.modifiers if m.type=='CLOTH').show_viewport=False
vg=cape.vertex_groups[0]
pins=[v.index for v in cape.data.vertices if any(g.group==vg.index and g.weight>.99 for g in v.groups)]
results=[]
for side in ['r','l']:
    name=f'R8H14 closed upper sleeve {side}';ob=bpy.data.objects[name]
    cloud=[];frames=[];matrices=[];goals=[]
    for f in range(120,301):
        sc.frame_set(f);bpy.context.view_layer.update()
        mat=rig.matrix_world @ rig.pose.bones[f'upperarm_{side}'].matrix
        v,_=gk.world_mesh(ob);inv=np.array(mat.inverted())
        local=v@inv[:3,:3].T+inv[:3,3];cloud.extend(local.tolist());frames.append(local)
        matrices.append(mat.copy());cv,_=gk.world_mesh(cape);goals.append(cv[pins])
    cloud=np.unique(np.asarray(cloud),axis=0)
    bm=bmesh.new()
    for p in cloud:bm.verts.new(p)
    hull=bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False)
    unused=[x for x in hull['geom_unused'] if isinstance(x,bmesh.types.BMVert)]
    if unused:bmesh.ops.delete(bm,geom=unused,context='VERTS')
    me=bpy.data.meshes.new('Read-only rigid sleeve envelope');bm.to_mesh(me);bm.free()
    me.calc_loop_triangles();v=np.array([x.co[:] for x in me.vertices]);t=np.array([list(x.vertices) for x in me.loop_triangles])
    support=ClosedSurfaceClearance(v,t)
    contacts=[];minimum=999.
    for j,(mat,points) in enumerate(zip(matrices,goals)):
        inv=np.array(mat.inverted());local=points@inv[:3,:3].T+inv[:3,3]
        for pin,point in zip(pins,local):
            d=support.signed(point);minimum=min(minimum,d)
            if d<.012:contacts.append(dict(frame=120+j,pin=pin,signed_clearance_m=float(d)))
    np.savez_compressed(out/f'sleeve_{side}.npz',vertices=v,triangles=t)
    results.append(dict(side=side,vertices=len(v),triangles=len(t),minimum_pin_clearance_m=float(minimum),pin_conflicts=contacts,
        cloud_points=len(cloud),maximum_source_local_travel_m=float(np.linalg.norm(np.asarray(frames)-frames[0],axis=2).max())))
(out/'survey.json').write_text(json.dumps(dict(results=results,scope='Read-only fixed convex bone-frame sleeve envelope proposal. Pin conflict means refuse; covering a support mesh is not by itself full actual body coverage or visual approval.'),indent=2))
print('## Rigid sleeve survey',[(r['side'],r['minimum_pin_clearance_m'],len(r['pin_conflicts'])) for r in results],flush=True)
