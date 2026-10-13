"""Close actual body boundary loops without convexifying the posed silhouette."""
import bmesh
import bpy
import numpy as np
from mathutils import Vector


def topology(body, points, close_remaining=False, outward=False, fan_caps=False):
    groups, representatives, mapping = {}, [], []
    shape_keys = body.data.shape_keys
    for v in body.data.vertices:
        signature = (tuple(v.co), tuple(sorted((g.group,g.weight) for g in v.groups)),
            tuple(tuple(key.data[v.index].co) for key in shape_keys.key_blocks) if shape_keys else ())
        if signature not in groups:
            groups[signature] = len(representatives)
            representatives.append(v.index)
        mapping.append(groups[signature])
    bm = bmesh.new()
    verts = [bm.verts.new(points[i]) for i in representatives]
    skipped = []
    for polygon in body.data.polygons:
        ids = [mapping[i] for i in polygon.vertices]
        ids = [v for i,v in enumerate(ids) if v != ids[i-1]]
        if len(set(ids)) < 3:
            skipped.append(polygon.index)
            continue
        try:
            bm.faces.new([verts[i] for i in ids])
        except ValueError:
            skipped.append(polygon.index)
    before = dict(vertices=len(bm.verts),faces=len(bm.faces),
        boundary_edges=sum(e.is_boundary for e in bm.edges),
        overconnected_edges=sum(len(e.link_faces)>2 for e in bm.edges))
    assert not before['overconnected_edges'], before
    caps = bmesh.ops.holes_fill(bm,edges=[e for e in bm.edges if e.is_boundary],sides=0)['faces']
    extra_caps = []
    centroid_support = []
    if fan_caps:
        edges = {e for e in bm.edges if e.is_boundary}
        adjacent = {}
        for edge in edges:
            for vertex in edge.verts:
                adjacent.setdefault(vertex,[]).append(edge)
        assert all(len(v)==2 for v in adjacent.values()),'Boundary is not a disjoint cycle'
        original_ids = {v:i for i,v in enumerate(verts)}
        while edges:
            edge = edges.pop()
            loop = [edge.verts[0],edge.verts[1]]
            previous, current = loop
            while current != loop[0]:
                next_edge = next(e for e in adjacent[current] if e != edge)
                if next_edge not in edges:
                    assert next_edge.other_vert(current)==loop[0]
                    break
                edges.remove(next_edge)
                other = next_edge.other_vert(current)
                if other == loop[0]:
                    break
                loop.append(other)
                previous,current,edge=current,other,next_edge
            support = [original_ids[v] for v in loop]
            center = bm.verts.new(sum((v.co for v in loop),Vector())/len(loop))
            centroid_support.append(support)
            verts.append(center)
            for i,first in enumerate(loop):
                second = loop[(i+1)%len(loop)]
                boundary = next(e for e in first.link_edges if second in e.verts and e.is_boundary)
                linked = boundary.link_loops[0]
                forward = linked.vert == first and linked.link_loop_next.vert == second
                extra_caps.append(bm.faces.new([second,first,center] if forward else [first,second,center]))
    elif close_remaining:
        extra_caps = bmesh.ops.triangle_fill(bm,edges=[e for e in bm.edges if e.is_boundary],
            use_beauty=True,use_dissolve=False)['geom']
    assert len(bm.verts) == len(representatives)+len(centroid_support)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    component_volumes = []
    if outward:
        remaining = set(bm.faces)
        while remaining:
            seed = remaining.pop()
            component, pending = [seed], [seed]
            while pending:
                face = pending.pop()
                for edge in face.edges:
                    for other in edge.link_faces:
                        if other in remaining:
                            remaining.remove(other)
                            component.append(other)
                            pending.append(other)
            volume = 0.
            for face in component:
                p = [v.co for v in face.verts]
                volume += sum(p[0].dot(p[i].cross(p[i+1]))/6 for i in range(1,len(p)-1))
            if volume < 0:
                bmesh.ops.reverse_faces(bm,faces=component)
                volume = -volume
            component_volumes.append(volume)
    bm.verts.ensure_lookup_table()
    vertex_ids = {v:i for i,v in enumerate(verts)}
    faces = [[vertex_ids[v] for v in face.verts] for face in bm.faces]
    after = dict(vertices=len(bm.verts),faces=len(bm.faces),caps=len(caps),extra_cap_geometry=len(extra_caps),
        component_volumes=component_volumes,
        boundary_edges=sum(e.is_boundary for e in bm.edges),
        nonmanifold_edges=sum(not e.is_manifold for e in bm.edges),
        volume=bm.calc_volume(signed=True))
    bm.free()
    assert not after['nonmanifold_edges'] and after['volume']>1e-6,after
    assert not outward or min(component_volumes)>1e-9,after
    return dict(source_indices=representatives,aliases=mapping,faces=faces,centroid_support=centroid_support,
        before=before,after=after,skipped_duplicate_or_degenerate_faces=skipped)


def alias_error(points, info):
    mapped = np.asarray(points)[info['source_indices']][info['aliases']]
    return float(np.abs(mapped-np.asarray(points)).max())


def closed_surface(fit,frame,prior,end,collection):
    body=bpy.data.objects['Foot R1 | body']
    body.hide_viewport=False
    body.hide_set(False)
    frame(1)
    points=fit.evaluated(body)[0]
    info=topology(body,points,outward=True,fan_caps=True)
    phases=np.arange(1,end+.001,.5)
    tracks=[]
    maximum=0.
    for phase in phases:
        frame(float(phase))
        source=np.array([list(p) for p in fit.evaluated(body)[0]])
        maximum=max(maximum,alias_error(source,info))
        canonical=source[info['source_indices']]
        generated=[canonical[ids].mean(axis=0) for ids in info['centroid_support']]
        tracks.append(np.concatenate((canonical,np.array(generated)),axis=0))
    assert maximum<2e-6,maximum
    mesh=bpy.data.meshes.new('R24 actual closed body surface')
    mesh.from_pydata(tracks[0],[],info['faces'])
    mesh.update()
    obj=bpy.data.objects.new('R24 | source-tracked actual closed body',mesh)
    collection.objects.link(obj)
    obj.hide_render=True
    obj.hide_viewport=False
    for index,coords in enumerate([tracks[0],*tracks]):
        key=obj.shape_key_add(name='Basis' if index==0 else f'Input {index:04d}')
        obj.data.shape_keys.use_relative=False
        key.interpolation='KEY_LINEAR'
        key.data.foreach_set('co',np.asarray(coords,dtype=np.float32).ravel())
    keys=obj.data.shape_keys
    for index,phase in enumerate(phases,1):
        keys.eval_time=keys.key_blocks[f'Input {index:04d}'].frame
        keys.keyframe_insert(data_path='eval_time',frame=float(phase))
    keys.animation_data.action.name='R24 | actual surface half-frame input clock'
    keys.animation_data.action.use_fake_user=True
    for curve in prior.ac.channelbag(keys.animation_data.action,keys.animation_data.action_slot).fcurves:
        for key in curve.keyframe_points:
            key.interpolation='LINEAR'
    mod=obj.modifiers.new('R24 | actual closed body native contact','COLLISION')
    mod.show_viewport=mod.show_render=True
    obj.collision.thickness_outer=.035
    obj.collision.thickness_inner=.006
    obj.collision.cloth_friction=.2
    obj.collision.use_culling=obj.collision.use_normal=True
    frame(1)
    info['topology_faces']=info['faces']
    info.update(object=obj.name,source=body.name,selection_indices=list(range(len(body.data.vertices))),
        actual_closed_surface=True,phase_step=.5,phases=phases.tolist(),
        maximum_source_alias_drift=maximum,radial_padding=0.,outer_margin=.035,
        original_skin_tracks=True,vertices=len(mesh.vertices),faces=len(mesh.polygons))
    return [obj],[info]
