"""Bounded pre-bake garment fitting against actual evaluated equipped surfaces."""
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def evaluated(obj):
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = ev.to_mesh()
    mesh.calc_loop_triangles()
    co = np.array([tuple(ev.matrix_world @ v.co) for v in mesh.vertices])
    faces = np.array([t.vertices[:] for t in mesh.loop_triangles])
    ev.to_mesh_clear()
    return co, faces


def fit(points, faces, colliders, margin=.010, max_move=.080, collar_count=41, collar_limit=.030):
    original = np.array(points).copy()
    co = original.copy()
    trees = []
    for obj in colliders:
        surface, triangles = evaluated(obj)
        trees.append((obj.name, BVHTree.FromPolygons(surface.tolist(), triangles.tolist(), all_triangles=True)))
    history = []
    for iteration in range(20):
        moved = 0
        by_collider = {}
        for name, tree in trees:
            cloth_tree = BVHTree.FromPolygons(co.tolist(), faces.tolist(), all_triangles=True)
            pairs = cloth_tree.overlap(tree)
            intersecting = set(np.unique(faces[[i for i, _ in pairs]])) if pairs else set()
            for index, point in enumerate(co):
                # The actual hard-sewn edge is already excluded from object
                # response by the native setup; do not refit that attachment.
                if index < collar_count:
                    continue
                q, normal, _, distance = tree.find_nearest(Vector(point))
                signed = (Vector(point) - q).dot(normal)
                # An open distant surface is not a solid containment test.
                if distance > .040 and index not in intersecting:
                    continue
                if signed < margin:
                    co[index] += np.array(normal) * min(margin - signed, .006)
                    moved += 1
                    by_collider[name] = by_collider.get(name, 0) + 1
        displacement = np.linalg.norm(co - original, axis=1)
        row = dict(iteration=iteration, moved=moved, maximum_m=float(displacement.max()),
                   collar_maximum_m=float(displacement[:collar_count].max()), by_collider=by_collider)
        history.append(row)
        print('R33_ENTRY_FIT', row, flush=True)
        if displacement.max() > max_move or displacement[:collar_count].max() > collar_limit:
            return None, dict(state='STOP displacement guard', history=history)
        if not moved:
            break
    tree = BVHTree.FromPolygons(co.tolist(), faces.tolist(), all_triangles=True)
    contacts = {name: len(tree.overlap(other)) for name, other in trees}
    return co, dict(state='PREBAKE fit, not physics validation', history=history, contacts=contacts,
                    maximum_m=float(np.linalg.norm(co - original, axis=1).max()))
