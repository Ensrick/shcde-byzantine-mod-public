"""Read-only fold/strain diagnostic; no solver, Blender edit or motion filtering.

The force terms are reconstructed from recorded 60 fps positions, not actual
substep velocity/force readback. They are not a critical damping ratio.
"""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import numpy as np


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def oriented_sha(tri):
    tri = np.asarray(tri, dtype=np.int64)
    start = np.argmin(tri, axis=1)
    tri = tri[np.arange(len(tri))[:, None], (start[:, None] + np.arange(3)) % 3]
    tri = tri[np.lexsort((tri[:, 2], tri[:, 1], tri[:, 0]))]
    return hashlib.sha256(np.ascontiguousarray(tri).tobytes()).hexdigest()


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-14)


def topology(tri):
    edges = defaultdict(list)
    for index, face in enumerate(tri):
        for i, j in zip(face, np.roll(face, -1)):
            edges[tuple(sorted((int(i), int(j))))].append(index)
    assert all(len(v) in (1, 2) for v in edges.values()), 'Nonmanifold triangle mesh'
    all_edges = np.array(list(edges), dtype=np.int32)
    interior = np.array([k for k, v in edges.items() if len(v) == 2], dtype=np.int32)
    pairs = np.array([v for v in edges.values() if len(v) == 2], dtype=np.int32)
    return all_edges, interior, tri[pairs[:, 0]], tri[pairs[:, 1]]


def angular_state(x, edges, a, b):
    left, right = x[..., edges[:, 0], :], x[..., edges[:, 1], :]
    face_a, face_b = x[..., a, :].mean(axis=-2), x[..., b, :].mean(axis=-2)
    normal_a = unit(np.cross(left - right, face_a - right))
    normal_b = unit(np.cross(right - left, face_b - left))
    edge_direction = unit(left - right)
    angle = np.arctan2(np.sum(np.cross(normal_a, normal_b) * edge_direction, axis=-1),
                       np.sum(normal_a * normal_b, axis=-1))
    return angle, normal_a, normal_b


def metrics(rest, tri, recorded, fps, bend, damping, stretch, columns, upper_row):
    assert np.isfinite(rest).all() and np.isfinite(recorded).all()
    all_edges, edges, a, b = topology(tri)
    lengths = np.linalg.norm(rest[all_edges[:, 0]] - rest[all_edges[:, 1]], axis=-1)
    rest_angle, _, _ = angular_state(rest, edges, a, b)
    angle, normal_a, normal_b = angular_state(recorded, edges, a, b)
    velocity = np.gradient(recorded, 1 / fps, axis=0)
    edge_v = (velocity[:, edges[:, 0]] + velocity[:, edges[:, 1]]) * .5
    face_a_v = velocity[:, a].mean(axis=2) - edge_v
    face_b_v = velocity[:, b].mean(axis=2) - edge_v
    coefficient = bend * np.linalg.norm(rest[edges[:, 0]] - rest[edges[:, 1]], axis=-1) * .1
    delta = np.arctan2(np.sin(angle - rest_angle), np.cos(angle - rest_angle))
    elastic = coefficient[None] * delta
    damping_term = -damping * (np.sum(face_a_v * normal_a, axis=-1)
                               + np.sum(face_b_v * normal_b, axis=-1))
    strain = (np.linalg.norm(recorded[:, all_edges[:, 0]] - recorded[:, all_edges[:, 1]],
                             axis=-1) / lengths[None]) - 1
    quantiles = lambda x: dict(zip(('p10', 'p50', 'p90'), map(float, np.quantile(x, [.1, .5, .9]))))
    regions = {}
    for name, selection in [('all', np.ones(len(edges), dtype=bool)),
                            ('upper', edges[:, 0] // columns < upper_row),
                            ('lower', edges[:, 0] // columns >= upper_row)]:
        rms = lambda value: float(np.sqrt(np.mean(value[:, selection] ** 2)))
        e, d = rms(elastic), rms(damping_term)
        regions[name] = {
            'fold_edges': int(selection.sum()),
            'rest_angle_abs_degrees': quantiles(np.rad2deg(np.abs(rest_angle[selection]))),
            'fold_angle_temporal_range_degrees': quantiles(np.rad2deg(np.ptp(
                np.unwrap(angle[:, selection], axis=0), axis=0))),
            'estimated_elastic_term_rms': e,
            'estimated_damping_term_rms': d,
            'estimated_term_rms_ratio': d / e if e else None,
        }
    orientations = {}
    h = all_edges[:, 0] // columns == all_edges[:, 1] // columns
    v = all_edges[:, 0] % columns == all_edges[:, 1] % columns
    for label, selection in [('horizontal', h), ('vertical', v), ('diagonal', ~(h | v))]:
        orientations[label] = {'count': int(selection.sum()), 'rest_length_m': quantiles(lengths[selection])}
    return {'structural_edges': len(all_edges), 'interior_angular_hinges': len(edges),
            'mean_rest_edge_m': float(lengths.mean()),
            'linear_elastic_coefficient_stretch_over_mean_edge': float(stretch / lengths.mean()),
            'angular_elastic_coefficient_median': float(np.median(coefficient)),
            'orientations': orientations, 'regions': regions,
            'absolute_strain_p50_p95_p99_max': dict(zip(('p50', 'p95', 'p99', 'max'),
                map(float, np.quantile(np.abs(strain), [.5, .95, .99, 1])))),
            'limits': ['Velocity is centered 60 fps finite difference, one-sided at endpoints.',
                       'No native solver substep velocity or force was recorded.',
                       'The term RMS ratio is not a modal or critical damping ratio.',
                       'No cloth solve, actor-relative bounce, contacts or visual acceptance are checked.']}


def self_test():
    rest = np.array([[0., 0., 0.], [1., 0., 0.], [1., 1., 0.], [0., 1., 0.]])
    tri = np.array([[0, 1, 2], [0, 2, 3]])
    x = np.stack([rest + np.array([i * .02, i * .01, i * .03]) for i in range(5)])
    e, interior, a, b = topology(tri)
    ra, _, _ = angular_state(rest, interior, a, b)
    aa, na, nb = angular_state(x, interior, a, b)
    assert np.max(np.abs(ra - aa)) < 1e-12
    vel = np.gradient(x, 1 / 60, axis=0)
    ve = (vel[:, interior[:, 0]] + vel[:, interior[:, 1]]) * .5
    term = np.sum((vel[:, a].mean(axis=2) - ve) * na, axis=-1)
    term += np.sum((vel[:, b].mean(axis=2) - ve) * nb, axis=-1)
    assert np.max(np.abs(term)) < 1e-12, 'Coherent translation must not produce fold damping'
    q, _ = np.linalg.qr(np.array([[.2, .6, .8], [.7, .1, .3], [.1, .9, .4]]))
    if np.linalg.det(q) < 0: q[:, 0] *= -1
    rot, _, _ = angular_state(rest @ q, interior, a, b)
    assert np.max(np.abs(rot - ra)) < 1e-12
    print('Self tests PASS: coherent translation and proper rigid rotation invariance')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', required=True, type=Path)
    parser.add_argument('--raw', required=True, type=Path)
    parser.add_argument('--start', required=True, type=int)
    parser.add_argument('--end', required=True, type=int)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--bend', type=float, default=.006)
    parser.add_argument('--damping', type=float, default=.1)
    args = parser.parse_args()
    self_test()
    before = {str(p): sha(p) for p in [args.input, args.raw]}
    with np.load(args.input, allow_pickle=False) as data:
        rest, triangles = data['positions'].copy(), data['triangles'].copy()
    with np.load(args.raw, allow_pickle=False) as data:
        assert oriented_sha(triangles) == oriented_sha(data['triangles']), 'Input/native oriented triangles differ'
        mask = (data['frames'] >= args.start) & (data['frames'] <= args.end)
        frames, samples = data['frames'][mask].copy(), data['positions'][mask].copy()
    assert np.array_equal(frames, np.arange(args.start, args.end + 1)), 'Incomplete requested window'
    after = {str(p): sha(p) for p in [args.input, args.raw]}
    assert before == after, 'Evidence changed while read'
    assert rest.shape == (3256, 3) and triangles.shape == (6264, 3)
    result = metrics(rest, triangles, samples, 60, args.bend, args.damping, 22, 37, 18)
    result.update({'input_sha256': before[str(args.input)], 'raw_sha256': before[str(args.raw)],
                   'actual_native_window': [args.start, args.end], 'bend': args.bend,
                   'bending_damping': args.damping, 'reader_sha256': sha(__file__),
                   'readback_unchanged': True})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    assert not args.output.exists(), 'Preserve old receipt'
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result['regions'], indent=2))
