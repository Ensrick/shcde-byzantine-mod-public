"""Stable cloth triangles with unchanged original points and corner data."""
import bmesh
import numpy as np


def explicit(obj):
    mesh=obj.data
    before=np.array([list(v.co) for v in mesh.vertices])
    weights=[sorted((g.group,g.weight) for g in v.groups) for v in mesh.vertices]
    uv={layer.name:{(loop.vertex_index,tuple(layer.data[loop.index].uv)) for loop in mesh.loops}
        for layer in mesh.uv_layers}
    old_faces=len(mesh.polygons)
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method='FIXED',ngon_method='EAR_CLIP')
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    assert np.array_equal(before,np.array([list(v.co) for v in mesh.vertices]))
    assert weights==[sorted((g.group,g.weight) for g in v.groups) for v in mesh.vertices]
    assert all(len(p.vertices)==3 for p in mesh.polygons)
    for layer in mesh.uv_layers:
        assert {(loop.vertex_index,tuple(layer.data[loop.index].uv)) for loop in mesh.loops}==uv[layer.name]
    return dict(before_faces=old_faces,after_faces=len(mesh.polygons),vertices=len(mesh.vertices),
                method='Explicit FIXED triangles before simulation; unchanged points/weights/per-vertex UV corner values',
                no_deformed_quad_retessellation=True)
