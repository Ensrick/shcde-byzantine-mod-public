"""Contact-scored shared translation fields; rejected moves cannot accumulate."""
import numpy as np
from mathutils import Vector
import fit


def solve(surfaces, body_points, body_faces, regions, fixed, obstacles):
    roles = tuple(surfaces)
    base = {r: np.array(surfaces[r][0]) for r in roles}
    current = {r: p.copy() for r, p in base.items()}
    fields = []

    def counts(points):
        vectors = {r: [Vector(v) for v in p] for r, p in points.items()}
        body = {r: len(fit.crossings(vectors[r], surfaces[r][1], body_points, body_faces)) for r in roles}
        layer = len(fit.crossings(vectors[roles[0]], surfaces[roles[0]][1], vectors[roles[1]], surfaces[roles[1]][1]))
        props = sum(len(fit.crossings(vectors[r], surfaces[r][1], op, of)) for r in roles for op, of in obstacles)
        return dict(body=body, layers=layer, props=props)

    def cost(report):
        return sum(report['body'].values())+report['layers']+report['props']

    initial = counts(current)
    score = initial
    for region in ('legs', 'Right_arm', 'Left_arm', 'outer_skirt'):
        target_faces = regions.get(region, [])
        if not target_faces:
            continue
        seeds = []
        target_indices = set()
        for role in roles:
            points = [Vector(v) for v in current[role]]
            pairs = fit.crossings(points, surfaces[role][1], body_points, target_faces)
            target_indices.update(v for first, second in pairs for v in target_faces[second])
            ids = {i for first, second in pairs for i in surfaces[role][1][first] if not fixed[role][i]}
            if ids:
                seeds.extend(current[role][sorted(ids)])
        if not seeds:
            continue
        seeds = np.array(seeds)
        low, high = seeds.min(axis=0)-.025, seeds.max(axis=0)+.025
        target = np.array([body_points[i] for i in sorted(target_indices)])
        target_low, target_high = target.min(axis=0), target.max(axis=0)
        weights = {}
        for role, points in current.items():
            distance = np.linalg.norm(np.maximum(np.maximum(low-points, points-high), 0), axis=1)
            u = np.clip(1-distance/.55, 0, 1)
            weights[role] = u*u*(3-2*u)
            weights[role][fixed[role]] = 0
        best = current
        best_score = score
        best_shift = np.zeros(3)
        for coordinate, axis in enumerate(np.eye(3)):
            for sign in (-1, 1):
                clearance = (target_high[coordinate]-low[coordinate] if sign == 1 else high[coordinate]-target_low[coordinate])+.012
                # Choose the release extent from the actual intersected body
                # faces. A fixed 16 cm cap can leave a sheet straddling the calf.
                for distance in sorted(set([.035, .070, .110, min(.32, max(.035, clearance)), min(.32, max(.035, clearance*1.15))])):
                    shift = axis*sign*distance
                    candidate = {r: points+weights[r][:, None]*shift for r, points in current.items()}
                    report = counts(candidate)
                    # Minimize all equipped body/layer/prop crossings together,
                    # rather than approving a body pass that damages another layer.
                    if cost(report) < cost(best_score):
                        best, best_score, best_shift = candidate, report, shift
        fields.append(dict(region=region, seed_vertices=len(seeds), bounds=[low.tolist(), high.tolist()],
            shift_m=best_shift.tolist(), before=score, after=best_score))
        current, score = best, best_score
    return current, dict(before=initial, after=score, fields=fields,
        maximum_correction_m={r: float(np.linalg.norm(current[r]-base[r], axis=1).max()) for r in roles})
