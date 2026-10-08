"""Fit the initial cape behind the actual body, before any simulation."""
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def fit(initial, faces, colliders, radial=False, limit=.12):
    trees = []
    for obj in colliders:
        if not any(term in obj.name for term in ('transfer body and dependent drape', 'sheathed')):
            continue
        ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = ev.to_mesh()
        mesh.calc_loop_triangles()
        points = [tuple(ev.matrix_world @ v.co) for v in mesh.vertices]
        triangles = [t.vertices[:] for t in mesh.loop_triangles]
        trees.append((obj.name, BVHTree.FromPolygons(points, triangles, all_triangles=True)))
        ev.to_mesh_clear()
    assert len(trees) == 6
    minimum = np.zeros(len(initial))
    center = np.array((.91, .02, 0.))
    direction = initial - center
    direction[:, 2] = 0
    direction /= np.maximum(np.linalg.norm(direction, axis=1), 1e-8)[:, None]
    for index, point in enumerate(initial):
        for name, tree in trees:
            if radial:
                origin = center + direction[index] * 2
                origin[2] = point[2]
                q, normal, face, distance = tree.ray_cast(Vector(origin), Vector(-direction[index]), 2)
            else:
                q, normal, face, distance = tree.ray_cast(Vector((3, point[1], point[2])), Vector((-1, 0, 0)), 4)
            if q is not None:
                difference = np.dot(np.array(q) - point, direction[index]) if radial else q.x - point[0]
                minimum[index] = max(minimum[index], difference + .016)
    # Spread the correction with a bounded spatial slope instead of independent
    # nearest-normal pushes, which kinked the initial material grid.
    delta = minimum.copy()
    edges = set()
    for tri in faces:
        for i in range(3):
            edges.add(tuple(sorted((int(tri[i]), int(tri[(i + 1) % 3])))))
    edges = np.array(sorted(edges))
    step = np.linalg.norm(initial[edges[:, 0]] - initial[edges[:, 1]], axis=1) * .4
    for _ in range(50):
        previous = delta.copy()
        np.maximum.at(delta, edges[:, 0], previous[edges[:, 1]] - step)
        np.maximum.at(delta, edges[:, 1], previous[edges[:, 0]] - step)
        if np.abs(delta - previous).max() < 1e-6:
            break
    print('R33_BACK_FIT_BOUND', float(delta.max()), int(delta.argmax()), initial[delta.argmax()].tolist(), flush=True)
    assert delta.max() < limit if radial else delta.max() < .32, 'Stop an unbounded initial garment refit'
    result = initial.copy()
    if radial:
        result += direction * delta[:, None]
    else:
        result[:, 0] += delta
    return result, dict(direction='Radial from torso axis' if radial else [1, 0, 0], margin_m=.016, maximum_m=float(delta.max()),
        seam_maximum_m=float(delta[:41].max()), changed_points=int((delta > 1e-6).sum()),
        radial_displacement_limit_m=limit if radial else None,
        z_and_hem_preserved=True, surfaces=[name for name, _ in trees],
        purpose='Initial fit only, no post-bake projection')


def radial_fit(initial, faces, colliders):
    return fit(initial, faces, colliders, radial=True)
