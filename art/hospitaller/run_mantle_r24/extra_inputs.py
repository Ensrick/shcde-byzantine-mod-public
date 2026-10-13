"""Local source-tracked closed bridge and the two implicated shield straps."""
import bmesh
import bpy
import numpy as np


def closed_selection(source, ids, name, end, collection, fit, frame, prior, keys, padding, margin):
    samples = []
    for phase in range(1, end+1):
        frame(phase)
        points = np.array([list(p) for p in fit.evaluated(source)[0]])
        assert len(points) == len(source.data.vertices)
        samples.append(points)
    samples = np.array(samples)
    bm = bmesh.new()
    mapping = {bm.verts.new(p):i for i,p in zip(ids, samples[0, ids])}
    result = bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False)
    unused = {v for v in result['geom_unused']+result['geom_interior'] if isinstance(v,bmesh.types.BMVert) and v.is_valid}
    if unused:
        bmesh.ops.delete(bm,geom=list(unused),context='VERTS')
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.verts.ensure_lookup_table()
    assert len(bm.faces)>=4 and all(e.is_manifold for e in bm.edges)
    witnesses = [mapping[v] for v in bm.verts]
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name,mesh)
    collection.objects.link(obj)
    obj.hide_render = True
    obj.hide_viewport = False
    tracks = samples[:,witnesses].copy()
    radial = tracks-samples[:,ids].mean(axis=1)[:,None,:]
    tracks += padding*radial/np.linalg.norm(radial,axis=2)[:,:,None]
    keys(obj,tracks,name+' clock',prior)
    mod = obj.modifiers.new('R24 | local closed native contact','COLLISION')
    mod.show_viewport = mod.show_render = True
    obj.collision.thickness_outer = margin
    obj.collision.thickness_inner = .006
    obj.collision.cloth_friction = .2
    obj.collision.use_culling = obj.collision.use_normal = True
    frame(1)
    return obj,dict(object=obj.name,source=source.name,source_indices=witnesses,
        selection_indices=ids,vertices=len(mesh.vertices),faces=len(mesh.polygons),
        radial_padding=padding,outer_margin=margin,original_skin_tracks=True,
        scope='Local R24 bridging of observed skin/input gaps or closed implicated strap; no rendered geometry edits')
