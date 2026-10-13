"""Bounded free-cloth dressing fit; never filter or project baked animation."""
from collections import defaultdict

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from clean_preflight import surface
from static_isolation import dump, fit, sha

DIRECTIONS = [Vector((.231, .557, .797)).normalized(), Vector((.719, -.331, .611)).normalized()]


def components(points, faces):
    adjacent = defaultdict(set)
    for face in faces:
        for a, b in zip(face, face[1:] + face[:1]):
            adjacent[a].add(b)
            adjacent[b].add(a)
    pending = set(adjacent)
    result = []
    while pending:
        ids, stack = set(), [min(pending)]
        while stack:
            index = stack.pop()
            if index in ids:
                continue
            ids.add(index)
            stack.extend(adjacent[index] - ids)
        pending -= ids
        selected = [face for face in faces if face[0] in ids]
        edges = defaultdict(int)
        for face in selected:
            for a, b in zip(face, face[1:] + face[:1]):
                edges[tuple(sorted((a, b)))] += 1
        closed = all(count == 2 for count in edges.values())
        bounds = [(min(points[index][axis] for index in ids), max(points[index][axis] for index in ids))
                  for axis in range(3)]
        result.append((closed, BVHTree.FromPolygons(points, selected, all_triangles=True), bounds))
    return result


def inside(tree, point):
    votes = []
    for direction in DIRECTIONS:
        start, hits = point.copy(), 0
        for _ in range(64):
            location, _, _, _ = tree.ray_cast(start, direction, 32.)
            if location is None:
                break
            hits += 1
            start = location + direction * 1e-5
        else:
            raise AssertionError('Starting-fit ray did not terminate')
        votes.append(bool(hits % 2))
    assert votes[0] == votes[1], 'Ambiguous initial containment'
    return votes[0]


def correction(point, tree, closed, margin):
    near, normal, _, distance = tree.find_nearest(point)
    contained = any(inside(component, point) for is_closed, component, bounds in closed
                    if is_closed and all(low - 1e-5 <= point[axis] <= high + 1e-5
                                         for axis, (low, high) in enumerate(bounds)))
    if contained:
        direction = near - point
        if direction.length < 1e-7:
            direction = normal.copy()
        return direction.normalized() * min(distance + margin, .01), True
    if distance < margin:
        direction = point - near
        if direction.length < 1e-7:
            direction = normal.copy()
        return direction.normalized() * min(margin - distance, .01), False
    return Vector(), False


def face_separation(points, ids, vertices, target_ids, margin):
    first, second, third = (points[index] for index in ids)
    normal = (second - first).cross(third - first).normalized()
    assert normal.length > .99, 'Degenerate fit face'
    span = max((vertices[index] - first).dot(normal) for index in target_ids)
    return normal * min(max(span + margin, .001), .01)


def dress(obj, cloth, obstacles, out, max_move=.20):
    obj.data.calc_loop_triangles()
    faces = [tuple(triangle.vertices) for triangle in obj.data.loop_triangles]
    original = [obj.matrix_world @ vertex.co for vertex in obj.data.vertices]
    points = [point.copy() for point in original]
    group = obj.vertex_groups[cloth.settings.vertex_group_mass].index
    hard = {vertex.index for vertex in obj.data.vertices if any(g.group == group and g.weight > .99 for g in vertex.groups)}
    fixtures = []
    for obstacle in obstacles:
        vertices, triangles = fit.evaluated(obstacle)
        fixtures.append((obstacle.name, vertices, triangles,
            BVHTree.FromPolygons(vertices, triangles, all_triangles=True), components(vertices, triangles),
            cloth.collision_settings.distance_min + obstacle.collision.thickness_outer + .001))
    rows = []
    for iteration in range(80):
        moved, pairs_remaining, deficits = 0, {}, {}
        for name, vertices, triangles, tree, closed, margin in fixtures:
            for index, point in enumerate(points):
                if index in hard:
                    continue
                delta, _ = correction(point, tree, closed, margin)
                if delta.length > 1e-6:
                    points[index] += delta
                    moved += 1
            pairs = [(a, b) for a, b in fit.crossings(points, faces, vertices, triangles) if not set(faces[a]) <= hard]
            for face in sorted({a for a, _ in pairs}):
                ids = faces[face]
                samples = [sum((points[i] for i in ids), Vector()) / 3]
                samples += [(points[ids[i]] + points[ids[(i + 1) % 3]]) / 2 for i in range(3)]
                candidates = [correction(point, tree, closed, margin)[0] for point in samples]
                delta = max(candidates, key=lambda value:value.length)
                if delta.length <= 1e-6:
                    # Thin hardware can cross a face without touching its samples.
                    # Separate the face plane from the actual intersecting triangles.
                    target_ids = {vertex for a,b in pairs if a == face for vertex in triangles[b]}
                    delta = face_separation(points, ids, vertices, target_ids, margin)
                for index in ids:
                    if index not in hard and delta.length > 1e-6:
                        points[index] += delta * .5
                        moved += 1
            pairs_remaining[name] = len(pairs)
            deficits[name] = sum(correction(point, tree, closed, margin)[0].length > 1e-5
                                 for index, point in enumerate(points) if index not in hard)
        maximum = max((p - q).length for p, q in zip(points, original))
        row = dict(iteration=iteration, moved=moved, maximum_world_shift=maximum,
                   free_surface_pairs=pairs_remaining, remaining_vertex_constraints=deficits)
        rows.append(row)
        dump(out, dict(initial_fit_only=True, postprojection=False, displacement_guard=max_move,
            hard_vertices=len(hard), history=rows,
            limits='Two-ray closed-component containment plus actual surface crossings/Euclidean shells. Open component containment is unavailable. No native motion/continuous-time approval.'))
        np.savez_compressed(out.with_name('fit_progress.npz'),
            before_world=np.array([list(point) for point in original]),
            current_world=np.array([list(point) for point in points]))
        assert maximum <= max_move, 'Starting-fit displacement guard exceeded; no bake'
        print('R25 DRESS FIT', iteration, moved, maximum, sum(pairs_remaining.values()), flush=True)
        if not moved and not sum(pairs_remaining.values()) and not sum(deficits.values()):
            break
    else:
        raise AssertionError('Starting fit did not converge; no bake')
    inverse = obj.matrix_world.inverted()
    obj.data.vertices.foreach_set('co', np.array([list(inverse @ point) for point in points], dtype=np.float32).ravel())
    obj.data.update()
    final = surface(obj)
    assert final['zero_edges'] == final['degenerate_triangles'] == final['disjoint_self_crossings'] == 0
    actual = [obj.matrix_world @ vertex.co for vertex in obj.data.vertices]
    stored_maximum = max((p - q).length for p,q in zip(actual, original))
    assert stored_maximum <= max_move, 'Stored initial-fit displacement guard exceeded'
    assert max((actual[index] - original[index]).length for index in hard) < 2e-6
    readback = []
    for name, vertices, triangles, tree, closed, margin in fixtures:
        pairs = [(a,b) for a,b in fit.crossings(actual, faces, vertices, triangles) if not set(faces[a]) <= hard]
        deficits = sum(correction(point, tree, closed, margin - .001)[0].length > 1e-5
                       for index,point in enumerate(actual) if index not in hard)
        readback.append(dict(object=name, free_pairs=len(pairs), free_vertex_deficits=deficits,
            closed_components=sum(is_closed for is_closed,_,_ in closed),
            open_components=sum(not is_closed for is_closed,_,_ in closed)))
    assert all(not row['free_pairs'] and not row['free_vertex_deficits'] for row in readback), readback
    coordinates = out.with_name('initial_fit_coordinates.npz')
    np.savez_compressed(coordinates, before_world=np.array([list(point) for point in original]),
        after_world=np.array([list(point) for point in actual]),
        after_local=np.array([list(vertex.co) for vertex in obj.data.vertices]), hard=np.array(sorted(hard)))
    record = dict(initial_fit_only=True, postprojection=False, displacement_guard=max_move,
        maximum_world_shift=stored_maximum, pre_serialization_maximum_world_shift=maximum,
        margin_deficit_tolerance=1e-5,
        moved_vertices=sum((p - q).length > 1e-6 for p,q in zip(actual, original)),
        moved_indices=[index for index,(p,q) in enumerate(zip(actual, original)) if (p-q).length > 1e-6],
        hard_vertices=len(hard), hard_world_drift=max((actual[index] - original[index]).length for index in hard),
        history=rows, final_surface=final, stored_mesh_readback=readback,
        coordinates_sha256=sha(coordinates), free_contacts_clear=True,
        limits='Open-component volume containment is unavailable; actual surface crossings and proximity checked. No native motion/continuous-time approval.')
    dump(out, record)
    return record
