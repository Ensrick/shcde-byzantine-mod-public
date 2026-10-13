"""Offline material-metric diagnosis only. Never Blender/native solve or rest promotion.

Fits a planar metric by minimizing actual triangle-edge relative length errors.
Positive-area barrier discourages triangle flips; any remaining foldover is an
explicit failure. A row-arclength initialization is not the final pattern.
"""
from pathlib import Path
import argparse
import json
import hashlib
import numpy as np
from scipy.optimize import least_squares
from scipy.sparse import coo_matrix


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--maximum-evaluations', default=80, type=int)
    args = parser.parse_args()
    assert not args.output.exists()
    before = sha(args.input)
    with np.load(args.input, allow_pickle=False) as data:
        pos, tri = data['positions'].copy(), data['triangles'].copy()
    assert pos.shape == (3256, 3) and tri.shape == (6264, 3)
    rows, cols = 88, 37
    edges = np.unique(np.sort(np.vstack([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), axis=1), axis=0)
    length = np.linalg.norm(pos[edges[:, 0]] - pos[edges[:, 1]], axis=1)
    v = pos[tri]
    area = np.linalg.norm(np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]), axis=1) * .5
    angle_sum = np.zeros(len(pos))
    for k in range(3):
        a, b = v[:, (k + 1) % 3] - v[:, k], v[:, (k + 2) % 3] - v[:, k]
        angle = np.arctan2(np.linalg.norm(np.cross(a, b), axis=1), np.sum(a * b, axis=1))
        np.add.at(angle_sum, tri[:, k], angle)
    row, col = np.arange(len(pos)) // cols, np.arange(len(pos)) % cols
    interior = (row > 0) & (row < rows - 1) & (col > 0) & (col < cols - 1)
    defects = 2 * np.pi - angle_sum
    intrinsic = {}
    for name, mask in [('upper', interior & (row < 18)), ('join', interior & (row == 18)), ('lower', interior & (row > 18))]:
        ids = np.flatnonzero(mask)
        largest = ids[np.argmax(np.abs(defects[ids]))]
        intrinsic[name] = {'vertices': len(ids),
            'absolute_angle_defect_degrees_p50_p95_max': np.rad2deg(np.quantile(np.abs(defects[ids]), [.5, .95, 1])).tolist(),
            'largest_vertex': int(largest), 'largest_row_column': [int(largest // cols), int(largest % cols)],
            'largest_signed_defect_degrees': float(np.rad2deg(defects[largest]))}

    # Only an optimizer initialization. All actual graph edges enter the objective;
    # this is not the historical mean-row rest-key substitution.
    grid = pos.reshape(rows, cols, 3)
    horizontal = np.concatenate([np.zeros((rows, 1)), np.cumsum(np.linalg.norm(np.diff(grid, axis=1), axis=2), axis=1)], axis=1)
    horizontal -= horizontal[:, [18]]
    downward = np.concatenate([[0.], np.cumsum(np.median(np.linalg.norm(np.diff(grid, axis=0), axis=2), axis=1))])
    initial = np.stack([horizontal, np.repeat(downward[:, None], cols, axis=1)], axis=-1).reshape(-1, 2)
    # A three-coordinate gauge removes arbitrary translation/rotation only.
    fixed = np.array([18 * 2, 18 * 2 + 1, ((rows - 1) * cols + 18) * 2])
    free = np.setdiff1d(np.arange(len(pos) * 2), fixed)
    reduced_index = np.full(len(pos) * 2, -1); reduced_index[free] = np.arange(len(free))
    edge_cols = np.stack([edges[:, 0] * 2, edges[:, 0] * 2 + 1, edges[:, 1] * 2, edges[:, 1] * 2 + 1], axis=1)
    face_cols = np.stack([tri[:, 0] * 2, tri[:, 0] * 2 + 1, tri[:, 1] * 2, tri[:, 1] * 2 + 1, tri[:, 2] * 2, tri[:, 2] * 2 + 1], axis=1)
    full_base = initial.ravel().copy()
    # Keep planar faces above5% of their original3D area. This is a refusal
    # aid for an experiment, not a garment-design acceptance threshold.
    floor_fraction = .05

    def unpack(q):
        result = full_base.copy(); result[free] = q
        return result.reshape(-1, 2)

    def planar_area(x):
        a, b, c = x[tri[:, 0]], x[tri[:, 1]], x[tri[:, 2]]
        return .5 * ((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]))

    def residual(q):
        x = unpack(q)
        l = np.linalg.norm(x[edges[:, 0]] - x[edges[:, 1]], axis=1)
        barrier = np.minimum(planar_area(x) / area - floor_fraction, 0) * 10
        return np.concatenate([l / length - 1, barrier])

    def jacobian(q):
        x = unpack(q); d = x[edges[:, 0]] - x[edges[:, 1]]
        derivative = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-14) / length[:, None]
        edge_values = np.concatenate([derivative, -derivative], axis=1)
        a, b, c = x[tri[:, 0]], x[tri[:, 1]], x[tri[:, 2]]
        face_values = .5 * np.stack([b[:, 1] - c[:, 1], c[:, 0] - b[:, 0], c[:, 1] - a[:, 1],
                                     a[:, 0] - c[:, 0], a[:, 1] - b[:, 1], b[:, 0] - a[:, 0]], axis=1)
        active = planar_area(x) / area < floor_fraction
        face_values *= (active * 10 / area)[:, None]
        rows_index = np.concatenate([np.repeat(np.arange(len(edges)), 4), np.repeat(np.arange(len(tri)) + len(edges), 6)])
        cols_index = reduced_index[np.concatenate([edge_cols.ravel(), face_cols.ravel()])]
        values = np.concatenate([edge_values.ravel(), face_values.ravel()])
        mask = cols_index >= 0
        return coo_matrix((values[mask], (rows_index[mask], cols_index[mask])), shape=(len(edges) + len(tri), len(free))).tocsr()

    # Analytic derivative check on a deterministic random direction, prior to fit.
    q0 = initial.ravel()[free]; direction = np.random.default_rng(1967).normal(size=len(q0))
    direction /= np.linalg.norm(direction)
    eps = 1e-7
    fd = (residual(q0 + eps * direction) - residual(q0 - eps * direction)) / (2 * eps)
    analytic = jacobian(q0) @ direction
    derivative_error = float(np.linalg.norm(fd - analytic) / max(np.linalg.norm(fd), 1e-10))
    assert derivative_error < 1e-5, ('Sparse derivative check failed', derivative_error)
    fit = least_squares(residual, q0, jac=jacobian, method='trf', tr_solver='lsmr',
                        max_nfev=args.maximum_evaluations, ftol=1e-8, xtol=1e-8, gtol=1e-8,
                        tr_options={'maxiter': 300}, verbose=1)
    flat = unpack(fit.x)
    strain = np.linalg.norm(flat[edges[:, 0]] - flat[edges[:, 1]], axis=1) / length - 1
    ratios = planar_area(flat) / area
    assert np.isfinite(flat).all()
    after = sha(args.input); assert before == after
    args.output.mkdir(parents=True)
    # This is experimental optimizer evidence, NOT a cloth RestShape/import input.
    np.savez_compressed(args.output / 'diagnostic_embedding.npz', positions_2d=flat, original_edges=edges,
                        relative_length_error=strain, signed_area_ratio=ratios)
    report = {'status': 'OFFLINE PLANAR METRIC DIAGNOSIS ONLY; NOT CLOTH REST APPROVAL',
        'input_sha256': before, 'input_after_sha256': after, 'recipe_sha256': sha(__file__),
        'intrinsic_curvature': intrinsic, 'optimizer': {'success': bool(fit.success), 'status': int(fit.status),
            'message': fit.message, 'evaluations': fit.nfev, 'cost': float(fit.cost),
            'analytic_jacobian_relative_error': derivative_error, 'maximum_evaluations': args.maximum_evaluations},
        'planar_metric_errors': {'rms': float(np.sqrt(np.mean(strain ** 2))),
            'absolute_relative_edge_error_p50_p95_p99_max': np.quantile(np.abs(strain), [.5, .95, .99, 1]).tolist(),
            'minimum_signed_area_ratio': float(ratios.min()), 'nonpositive_faces': int((ratios <= 0).sum()),
            'below_barrier_faces': int((ratios < floor_fraction).sum())},
        'embedding_sha256': sha(args.output / 'diagnostic_embedding.npz'),
        'limits': ['Local numerical optimizer, not proof of the global optimum.',
            'No planar boundary-overlap/intersection check; no self-overlap acceptance is claimed.',
            'No proper tailoring/darts/seams were introduced.', 'No fitted Basis, pins, UVs, source assets or native simulations were edited.',
            'A planar metric cannot exactly preserve intrinsically curved triangles without cuts or strain.']}
    (args.output / 'METRIC_DIAGNOSIS.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__': main()
