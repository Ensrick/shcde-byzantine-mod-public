"""Closed anatomical collision hulls, derived from actual weighted body vertices."""
import bmesh
import bpy
import numpy as np
from mathutils import Vector

import entry_fit


def build(scene, collection):
    body = bpy.data.objects['R21 | transfer body and dependent drape']
    rig = bpy.data.objects['Templar']
    scene.frame_set(1)
    points, _ = entry_fit.evaluated(body)
    assert len(points) == len(body.data.vertices), 'Need verified evaluated-to-weight correspondence'
    bones = {}
    for group in body.vertex_groups:
        if group.name not in rig.pose.bones:
            continue
        name = group.name
        for side in ('Left', 'Right'):
            if side + 'Hand' in name:
                name = 'mixamorig:' + side + 'Hand'
        bones[group.index] = name
    selections = {}
    missing = []
    for vertex in body.data.vertices:
        weights = [(g.weight, bones[g.group]) for g in vertex.groups if g.group in bones and g.weight > 0]
        if not weights:
            missing.append(vertex.index)
            continue
        for weight, name in weights:
            if weight >= .30 or name == max(weights)[1]:
                selections.setdefault(name, []).append(vertex.index)
    assert not missing, ('Unweighted body collider region', len(missing))
    proxies, receipts = [], []
    for name, ids in selections.items():
        ids = sorted(set(ids))
        if len(ids) < 8:
            continue
        matrix = rig.matrix_world @ rig.pose.bones[name].matrix
        inverse = matrix.inverted()
        bm = bmesh.new()
        for index in ids:
            bm.verts.new(inverse @ Vector(points[index]))
        bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-6)
        result = bmesh.ops.convex_hull(bm, input=list(bm.verts), use_existing_faces=False)
        unused = list({v for v in result['geom_unused'] + result['geom_interior'] if isinstance(v, bmesh.types.BMVert) and v.is_valid})
        if unused:
            bmesh.ops.delete(bm, geom=unused, context='VERTS')
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        assert len(bm.faces) >= 4 and all(e.is_manifold for e in bm.edges), ('Open hull', name)
        mesh = bpy.data.meshes.new('R33 closed body hull ' + name)
        bm.to_mesh(mesh)
        bm.free()
        proxy = bpy.data.objects.new('R33 closed body contact ' + name, mesh)
        collection.objects.link(proxy)
        proxy.matrix_world = matrix
        proxy.rotation_mode = 'QUATERNION'
        proxy.hide_render = True
        proxy.modifiers.new('R33 closed outward surface', 'COLLISION')
        proxy.collision.thickness_outer = .004
        proxy.collision.thickness_inner = .004
        proxy.collision.cloth_friction = .05
        proxy.collision.use_normal = True
        proxy.collision.use_culling = True
        proxies.append((proxy, name))
        receipts.append(dict(bone=name, source_vertices=len(ids), hull_vertices=len(mesh.vertices),
                             hull_faces=len(mesh.polygons), closed=True))
    assert len(proxies) >= 10, 'Missing anatomical body coverage'
    for frame in np.arange(1, 144.001, .5):
        if frame % 24 == 0:
            print('R33_CLOSED_BODY_TRACK', frame, flush=True)
        scene.frame_set(int(frame), subframe=frame % 1)
        for proxy, name in proxies:
            proxy.matrix_world = rig.matrix_world @ rig.pose.bones[name].matrix
            for path in ('location', 'rotation_quaternion', 'scale'):
                proxy.keyframe_insert(path, frame=float(frame))
    for proxy, _ in proxies:
        for layer in proxy.animation_data.action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for key in curve.keyframe_points:
                            key.interpolation = 'LINEAR'
    scene.frame_set(1)
    print('R33_CLOSED_BODY', receipts, flush=True)
    return receipts
