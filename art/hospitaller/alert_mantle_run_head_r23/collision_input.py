"""Closed source-tracked collision inputs and bounded pre-simulation fitting."""
import bmesh
import bpy
import json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def key_tracks(obj, states, name, prior):
    for i, coords in enumerate([states[0], *states]):
        key = obj.shape_key_add(name='Basis' if i == 0 else f'Input {i:04d}')
        obj.data.shape_keys.use_relative = False
        key.interpolation = 'KEY_LINEAR'
        key.data.foreach_set('co', np.asarray(coords, dtype=np.float32).ravel())
    keys = obj.data.shape_keys
    for i in range(1, len(states)+1):
        keys.eval_time = keys.key_blocks[f'Input {i:04d}'].frame
        keys.keyframe_insert(data_path='eval_time', frame=i)
    keys.animation_data.action.name = name
    keys.animation_data.action.use_fake_user = True
    for curve in prior.ac.channelbag(keys.animation_data.action, keys.animation_data.action_slot).fcurves:
        for key in curve.keyframe_points:
            key.interpolation = 'LINEAR'


def closed_body(fit, frame, prior, end, collection, padding=.020, dominant=False):
    body = bpy.data.objects['Foot R1 | body']
    names = {g.index: g.name for g in body.vertex_groups if g.name.startswith('mixamorig:')}
    selected = {}
    for v in body.data.vertices:
        groups = [g for g in v.groups if g.group in names and g.weight > .12]
        if dominant and groups:
            groups = [max(groups, key=lambda g:g.weight)]
        for g in groups:
            selected.setdefault(names[g.group], []).append(v.index)
    source = []
    for f in range(1, end+1):
        frame(f)
        source.append(np.array([list(p) for p in fit.evaluated(body)[0]], dtype=np.float64))
    source = np.array(source)
    assert source.shape[1] == len(body.data.vertices)
    objects, receipts = [], []
    for name, ids in selected.items():
        if len(ids) < 8 or any(s in name for s in ('Hand', 'Leg', 'Foot', 'Toe', 'Head')):
            continue
        initial = source[0, ids]
        bm = bmesh.new()
        mapping = {bm.verts.new(p): i for i, p in zip(ids, initial)}
        result = bmesh.ops.convex_hull(bm, input=list(bm.verts), use_existing_faces=False)
        unused = {v for v in result['geom_unused']+result['geom_interior']
                  if isinstance(v, bmesh.types.BMVert) and v.is_valid}
        if unused:
            bmesh.ops.delete(bm, geom=list(unused), context='VERTS')
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.verts.ensure_lookup_table()
        assert len(bm.faces) >= 4 and all(e.is_manifold for e in bm.edges)
        witnesses = [mapping[v] for v in bm.verts]
        mesh = bpy.data.meshes.new('R23 collision hull '+name)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new('R23 | source-tracked closed '+name, mesh)
        collection.objects.link(obj)
        obj.hide_render = True
        obj.hide_viewport = False
        tracks = source[:, witnesses].copy()
        centers = source[:, ids].mean(axis=1)[:, None, :]
        radial = tracks-centers
        tracks += padding*radial/np.linalg.norm(radial, axis=2)[:, :, None]
        key_tracks(obj, tracks, 'R23 | collision input '+name, prior)
        mod = obj.modifiers.new('R23 | closed native contact', 'COLLISION')
        mod.show_viewport = mod.show_render = True
        obj.collision.thickness_outer = .035
        obj.collision.thickness_inner = .006
        obj.collision.cloth_friction = .2
        obj.collision.use_culling = obj.collision.use_normal = True
        objects.append(obj)
        receipts.append(dict(object=obj.name, source=body.name, source_indices=witnesses,
            selection_indices=ids, vertices=len(mesh.vertices), faces=len(mesh.polygons),
            radial_padding=padding, original_skin_tracks=True))
    assert len(objects) >= 5
    frame(1)
    return objects, receipts


def closed_shield(fit, frame, prior, end, collection):
    source=bpy.data.objects['R9 board | templar_heater']
    states=[]
    for f in range(1,end+1):
        frame(f)
        states.append(np.array([list(p) for p in fit.evaluated(source)[0]]))
    states=np.array(states)
    bm=bmesh.new()
    mapping={bm.verts.new(p):i for i,p in enumerate(states[0])}
    result=bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False)
    unused={v for v in result['geom_unused']+result['geom_interior'] if isinstance(v,bmesh.types.BMVert) and v.is_valid}
    if unused:
        bmesh.ops.delete(bm,geom=list(unused),context='VERTS')
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.verts.ensure_lookup_table()
    assert len(bm.faces)>=4 and all(e.is_manifold for e in bm.edges)
    witnesses=[mapping[v] for v in bm.verts]
    mesh=bpy.data.meshes.new('R23 closed shield input')
    bm.to_mesh(mesh)
    bm.free()
    obj=bpy.data.objects.new('R23 | source-tracked closed heater',mesh)
    collection.objects.link(obj)
    obj.hide_render=True
    tracks=states[:,witnesses].copy()
    radial=tracks-states.mean(axis=1)[:,None,:]
    padding=.012
    tracks+=padding*radial/np.linalg.norm(radial,axis=2)[:,:,None]
    key_tracks(obj,tracks,'R23 | shield collision input',prior)
    mod=obj.modifiers.new('R23 | unscaled shield contact','COLLISION')
    mod.show_viewport=mod.show_render=True
    obj.collision.use_culling=obj.collision.use_normal=True
    obj.collision.thickness_outer=.035
    obj.collision.thickness_inner=.006
    obj.collision.cloth_friction=.2
    frame(1)
    return obj,dict(object=obj.name,source=source.name,source_indices=witnesses,
        selection_indices=list(range(len(states[0]))),vertices=len(mesh.vertices),faces=len(mesh.polygons),
        radial_padding=padding,original_skin_tracks=True)


def fit_seed(obj, obstacles, fit, max_move=.20, clearance=.065, out=None, protect_collar=False):
    points = [obj.matrix_world@v.co for v in obj.data.vertices]
    original = [p.copy() for p in points]
    protected={i for i,p in enumerate(points) if protect_collar and abs(p.x)<.35 and p.z>3.65}
    trees = [(o.name, BVHTree.FromPolygons(*fit.evaluated(o), all_triangles=True)) for o in obstacles]
    margins={o.name:max(clearance,o.collision.thickness_outer+.018+.012) for o in obstacles}
    history = []
    last = {}
    for iteration in range(60):
        moved = 0
        for name, tree in trees:
            margin=margins[name]
            for i, p in enumerate(points):
                if i in protected:
                    continue
                near, normal, _, distance = tree.find_nearest(p)
                if distance > .3:
                    continue
                signed = (p-near).dot(normal)
                # At a nearest edge, normal projection is not Euclidean clearance.
                if signed >= 0 and distance > margin:
                    continue
                if signed < margin-1e-6:
                    points[i] += normal*min(margin-signed, .01)
                    last[i] = dict(object=name, signed=signed, distance=distance)
                    moved += 1
        maximum = max((p-q).length for p, q in zip(points, original))
        history.append(dict(iteration=iteration, moved=moved, maximum_shift=maximum))
        if maximum > max_move:
            order = sorted(range(len(points)), key=lambda i: (points[i]-original[i]).length, reverse=True)[:30]
            diagnostic = dict(state='FAILED pre-bake displacement guard', history=history,
                largest=[dict(vertex=i, original=list(original[i]), final=list(points[i]),
                    displacement=(points[i]-original[i]).length, last=last.get(i)) for i in order])
            if out:
                out.write_text(json.dumps(diagnostic, indent=2)+'\n')
            print('R23 SEED FAILED', json.dumps(diagnostic), flush=True)
            raise AssertionError(('Seed fitting exceeds local guard', history[-1]))
        if not moved:
            break
    inverse = obj.matrix_world.inverted()
    for v, p in zip(obj.data.vertices, points):
        v.co = inverse@p
    obj.data.update()
    return dict(initial_fit_only=True, postprojection=False, maximum_shift=maximum,
        moved_vertices=sum((p-q).length>1e-6 for p, q in zip(points, original)),
        clearance=clearance, displacement_guard=max_move, history=history,
        per_obstacle_clearance=margins,
        protected_central_collar_vertices=sorted(protected),
        protected_central_collar_shift=max(((points[i]-original[i]).length for i in protected),default=0))
