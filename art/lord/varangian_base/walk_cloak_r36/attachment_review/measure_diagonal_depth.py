"""Bounded geometric depth on captured intersecting shell diagonals; no Blender."""
import heapq
import json
from pathlib import Path
import time
import numpy as np
import contact_gate_dense18 as gate

OUT = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r36/attachment_review/dense18_physics_v1')
TOLERANCE_M = 1e-5


def winding(point, body):
    a, b, c = (body[:, i] - point for i in range(3))
    la, lb, lc = (np.linalg.norm(v, axis=1) for v in (a, b, c))
    numerator = np.einsum('ij,ij->i', a, np.cross(b, c))
    denominator = la * lb * lc + np.einsum('ij,ij->i', a, b) * lc
    denominator += np.einsum('ij,ij->i', b, c) * la + np.einsum('ij,ij->i', c, a) * lb
    return float(np.sum(2 * np.arctan2(numerator, denominator)) / (4 * np.pi))


def nearest_distance(point, body):
    """Exact closest point to a finite triangle soup, in double arithmetic."""
    a, b, c = body[:, 0], body[:, 1], body[:, 2]
    ab, ac = b - a, c - a
    ap = point - a
    aa, bb, cc = np.einsum('ij,ij->i', ab, ab), np.einsum('ij,ij->i', ab, ac), np.einsum('ij,ij->i', ac, ac)
    d, e = np.einsum('ij,ij->i', ap, ab), np.einsum('ij,ij->i', ap, ac)
    denominator = aa * cc - bb * bb
    u = (d * cc - e * bb) / denominator
    v = (e * aa - d * bb) / denominator
    projected = a + ab * u[:, None] + ac * v[:, None]
    squared = np.where((u >= 0) & (v >= 0) & (u + v <= 1),
                       np.einsum('ij,ij->i', point - projected, point - projected), np.inf)
    for j, k in ((0, 1), (1, 2), (2, 0)):
        start, delta = body[:, j], body[:, k] - body[:, j]
        factor = np.clip(np.einsum('ij,ij->i', point - start, delta) / np.einsum('ij,ij->i', delta, delta), 0, 1)
        q = start + factor[:, None] * delta
        squared = np.minimum(squared, np.einsum('ij,ij->i', point - q, point - q))
    return float(np.sqrt(squared.min()))


def segment_intersections(start, end, body):
    direction = end - start; e1, e2 = body[:, 1] - body[:, 0], body[:, 2] - body[:, 0]
    pv = np.cross(np.broadcast_to(direction, e2.shape), e2)
    determinant = np.einsum('ij,ij->i', e1, pv)
    inverse = np.divide(1., determinant, out=np.zeros_like(determinant), where=np.abs(determinant) > 1e-12)
    tv = start - body[:, 0]; u = np.einsum('ij,ij->i', tv, pv) * inverse; qv = np.cross(tv, e1)
    v = np.einsum('j,ij->i', direction, qv) * inverse; parameter = np.einsum('ij,ij->i', e2, qv) * inverse
    hit = (np.abs(determinant) > 1e-12) & (u >= -1e-7) & (v >= -1e-7) & (u + v <= 1 + 1e-7) & (parameter >= -1e-7) & (parameter <= 1 + 1e-7)
    values = sorted(np.clip(parameter[hit], 0, 1).tolist())
    unique = [0.]
    for value in values:
        if value - unique[-1] > 1e-10: unique.append(value)
    if 1 - unique[-1] > 1e-10: unique.append(1.)
    return unique


def bounded_depth(start, end, body):
    parameters = segment_intersections(start, end, body)
    intervals = [(a, b) for a, b in zip(parameters, parameters[1:])
                 if abs(winding(start + (a + b) * .5 * (end - start), body)) > .5]
    length = float(np.linalg.norm(end - start)); heap = []; best = 0.; worst_point = None; evaluations = 0
    def evaluate(t):
        nonlocal evaluations
        evaluations += 1
        return nearest_distance(start + t * (end - start), body)
    for a, b in intervals:
        da, db = evaluate(a), evaluate(b)
        heapq.heappush(heap, (-((da + db + (b - a) * length) * .5), a, b, da, db))
    while heap and -heap[0][0] - best > TOLERANCE_M:
        assert evaluations < 5000, 'Bounded diagonal depth exceeded finite evaluation allowance'
        _, a, b, da, db = heapq.heappop(heap)
        middle = (a + b) * .5; dm = evaluate(middle)
        if dm > best: best, worst_point = dm, (start + middle * (end - start)).tolist()
        for lo, hi, dlo, dhi in ((a, middle, da, dm), (middle, b, dm, db)):
            upper = (dlo + dhi + (hi - lo) * length) * .5
            if upper > best: heapq.heappush(heap, (-upper, lo, hi, dlo, dhi))
    upper = max(best, -heap[0][0]) if heap else best
    assert upper - best <= TOLERANCE_M * 1.00001
    return {'inside_parameter_intervals': intervals, 'maximum_depth_lower_bound_m': best,
            'maximum_depth_upper_bound_m': upper, 'distance_tolerance_m': TOLERANCE_M,
            'worst_point_world_m': worst_point, 'nearest_distance_evaluations': evaluations}


def main():
    started = time.monotonic(); geometry_path = OUT / 'selected_geometry.npz'
    assert gate.sha(geometry_path) == '344ca5385d7489e785a51a73111a69158d2ab73ac635ccc5e559c2c953362fd3'
    diagnostics_path = OUT / 'selected_patch_diagnostics.json'
    assert gate.sha(diagnostics_path) == '516c29ce6698727a966e7950a9d8e9bcc41a1f5942631b5c231682c8a1b2d26c'
    rows = json.loads(diagnostics_path.read_text()); geometry = np.load(geometry_path, allow_pickle=False)
    result = {'scope': 'Eight captured RED phases; exact-shell quad diagonal paths only, not entire triangle maxima or all121 phases.',
              'method': 'Complete closed-surface winding for inside intervals, exact closest distance to actual triangle soup, Lipschitz branch-and-bound with10micrometre residual.',
              'rows': [], 'geometry_sha256': gate.sha(geometry_path), 'diagnostics_sha256': gate.sha(diagnostics_path)}
    for i, row in enumerate(rows):
        key = 'sample_' + str(i); triangles = geometry[key + '_cloth_triangles_source_ids']
        lookup = {int(j): point for j, point in zip(geometry[key + '_cloth_original_vertex_ids'], geometry[key + '_cloth_positions'])}
        body = geometry[key + '_body_positions'][geometry[key + '_body_triangles']]
        assert row['body_topology']['closed_consistent_surface'] and row['body_topology']['degenerate_triangles'] == 0
        # Two triangles per sheet: their shared edge is the actual evaluated diagonal.
        diagonals = [sorted(set(triangles[j]) & set(triangles[j + 1])) for j in (0, 2)]
        assert all(len(edge) == 2 for edge in diagonals)
        record = {'target': row['target'], 'frame': row['frame'], 'face_id': row['face_id'], 'diagonals': []}
        for edge in diagonals:
            record['diagonals'].append({'shell_vertex_ids': [int(j) for j in edge],
                                        **bounded_depth(lookup[int(edge[0])], lookup[int(edge[1])], body)})
        result['rows'].append(record)
    result['elapsed_seconds'] = time.monotonic() - started
    output = OUT / 'BOUNDED_DIAGONAL_DEPTH.json'; assert not output.exists()
    output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'output_sha256': gate.sha(output), 'elapsed_seconds': result['elapsed_seconds'],
                     'depth_intervals_mm': [(r['target'], r['frame'],
                       max(d['maximum_depth_lower_bound_m'] for d in r['diagonals']) * 1000,
                       max(d['maximum_depth_upper_bound_m'] for d in r['diagonals']) * 1000) for r in result['rows']]}, indent=2))


if __name__ == '__main__': main()
