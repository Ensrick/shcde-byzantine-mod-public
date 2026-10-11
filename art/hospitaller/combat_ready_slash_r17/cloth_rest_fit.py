"""Fit a new cape's initial drape to the actual resting body, once before baking."""
import bpy
import json
from mathutils import Vector


def initial_clearance(obj,fit,colliders=None):
    assert bpy.context.scene.frame_current==1, 'Rest fit must use actual bake-start pose'
    obstacles=[]
    for target in colliders or [bpy.data.objects['Foot R1 | body']]:
        target.hide_viewport=False
        target.hide_set(False)
        vertices,faces=fit.evaluated(target)
        obstacles.append((target.name,vertices,faces,fit.tree(vertices,faces)))
    obj.data.calc_loop_triangles()
    triangles=[tuple(t.vertices) for t in obj.data.loop_triangles]
    points=[obj.matrix_world@v.co for v in obj.data.vertices]
    original=[p.copy() for p in points]
    def contacts():
        return {name:fit.crossings(points,triangles,vertices,faces)
            for name,vertices,faces,tree in obstacles}
    initial=contacts()
    before=sum(len(pairs) for pairs in initial.values())
    history=[before]
    for iteration in range(40):
        matches=contacts()
        if not any(matches.values()):
            break
        body_names={name for name,vertices,faces,tree in obstacles
            if name=='Foot R1 | body' or name.startswith('Foot R1 | closed skin ')}
        indices={v for name,pairs in matches.items() if name in body_names
            for i,j in pairs for v in triangles[i]}
        for i in indices:
            point=points[i]
            center=Vector((0,.1,point.z))
            direction=point-center
            direction.z=0
            if direction.length<1e-5:
                direction=Vector((0,1,0))
            direction.normalize()
            origin=center.copy()
            farthest=0
            for name,vertices,faces,tree in obstacles:
                if name not in body_names:
                    continue
                origin=center.copy()
                for ray in range(30):
                    hit,normal,index,distance=tree.ray_cast(origin,direction,6)
                    if hit is None:
                        break
                    farthest=max(farthest,(hit-center).dot(direction))
                    origin=hit+direction*.0001
            radius=(point-center).dot(direction)
            # A triangle can cross a limb even when rays through its corner
            # vertices miss that limb. Move all affected corners outward too.
            points[i]=center+direction*max(radius+.012,farthest+.04)
        # Equipment needs local clearance, not a torso ray that can carry the
        # drape through the shield board to reach its far side.
        for name,vertices,faces,tree in obstacles:
            if name in body_names:
                continue
            indices={v for i,j in matches[name] for v in triangles[i]}
            for i in indices:
                hit,normal,index,distance=tree.find_nearest(points[i])
                assert hit is not None
                delta=points[i]-hit
                direction=normal if delta.length<1e-6 or delta.dot(normal)<0 else delta.normalized()
                points[i]+=direction*.012
        history.append(sum(len(pairs) for pairs in contacts().values()))
    final=contacts()
    after=sum(len(pairs) for pairs in final.values())
    maximum=max((p-q).length for p,q in zip(points,original))
    record=dict(before=before,after=after,iterations=len(history)-1,history=history,
        setup_frame=1,initial_by_collider={n:len(p) for n,p in initial.items()},
        final_by_collider={n:len(p) for n,p in final.items()},
        maximum_initial_world_displacement=maximum,
        scope='New cloth copy initial/rest geometry only; no sample or post-bake projection, UV/topology unchanged.')
    print('INITIAL REST FIT OBSERVED',obj.name,json.dumps(record),flush=True)
    assert after==0 and maximum<1, (obj.name,before,after,maximum)
    inverse=obj.matrix_world.inverted()
    for v,point in zip(obj.data.vertices,points):
        v.co=inverse@point
    obj.data.update()
    fit.update()
    return record
