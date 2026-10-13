"""Read-only distortion localization and conservative flat-metric lower bounds."""
import hashlib
import json
from pathlib import Path
import numpy as np

INPUT = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r37/input_uniform_v1/input.npz')
EXTERNAL = Path('D:/CodexArtWork/Lord_Cape_Arms_R38/cape_diagnosis')
EMBEDDING = EXTERNAL / 'developed_metric_v1/diagnostic_embedding.npz'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
before = {str(p): sha(p) for p in [INPUT, EMBEDDING]}
with np.load(INPUT, allow_pickle=False) as a: pos, tri = a['positions'].copy(), a['triangles'].copy()
with np.load(EMBEDDING, allow_pickle=False) as a:
    edges, error, area_ratio = a['original_edges'].copy(), a['relative_length_error'].copy(), a['signed_area_ratio'].copy()
native_strain = 1 / (1 + error) - 1
summaries = {}
for name, mask in [('all', np.ones(len(edges), dtype=bool)), ('upper', edges[:, 0] // 37 < 18),
                   ('lower', edges[:, 0] // 37 > 18)]:
    summaries[name] = {
        'edge_count': int(mask.sum()),
        'flat_over_fitted_minus_one_abs_p50_p95_p99_max': np.quantile(np.abs(error[mask]), [.5, .95, .99, 1]).tolist(),
        'fitted_over_flat_minus_one_initial_native_abs_p50_p95_p99_max': np.quantile(np.abs(native_strain[mask]), [.5, .95, .99, 1]).tolist(),
        'initial_native_signed_minimum': float(native_strain[mask].min()),
        'initial_native_signed_maximum': float(native_strain[mask].max()),
    }
largest = []
for j in np.argsort(np.abs(native_strain))[-8:][::-1]:
    largest.append({'edge': edges[j].tolist(), 'row_column': [[int(v // 37), int(v % 37)] for v in edges[j]],
                    'fitted_edge_m': float(np.linalg.norm(pos[edges[j, 0]] - pos[edges[j, 1]])),
                    'flat_relative_length_error': float(error[j]), 'initial_native_strain': float(native_strain[j])})

# An optimistic necessary condition, independent of the local optimizer.
# For all edge lengths perturbed within +-epsilon, bound each corner's cosine
# by interval arithmetic on (b²+c²-a²)/(2bc). Summed corner-angle intervals
# must contain2pi for every interior vertex of a valid flat panel. Independent
# corners loosen the interval, so a violation is conclusive; success is not.
v = pos[tri]; adj = np.empty((len(tri), 3, 2)); opposite = np.empty((len(tri), 3))
for k in range(3):
    adj[:, k, 0] = np.linalg.norm(v[:, (k + 1) % 3] - v[:, k], axis=1)
    adj[:, k, 1] = np.linalg.norm(v[:, (k + 2) % 3] - v[:, k], axis=1)
    opposite[:, k] = np.linalg.norm(v[:, (k + 1) % 3] - v[:, (k + 2) % 3], axis=1)
row, col = np.arange(len(pos)) // 37, np.arange(len(pos)) % 37
interior = (row > 0) & (row < 87) & (col > 0) & (col < 36)


def feasible(epsilon):
    eps = epsilon[tri] if np.ndim(epsilon) else epsilon
    b, c, a = adj[:, :, 0], adj[:, :, 1], opposite
    numerator_low = (b * b + c * c) * (1 - eps) ** 2 - a * a * (1 + eps) ** 2
    numerator_high = (b * b + c * c) * (1 + eps) ** 2 - a * a * (1 - eps) ** 2
    denominator_low = 2 * b * c * (1 - eps) ** 2
    denominator_high = 2 * b * c * (1 + eps) ** 2
    cosine_low = np.where(numerator_low < 0, numerator_low / denominator_low, numerator_low / denominator_high)
    cosine_high = np.where(numerator_high < 0, numerator_high / denominator_high, numerator_high / denominator_low)
    minimum, maximum = np.zeros(len(pos)), np.zeros(len(pos))
    for k in range(3):
        np.add.at(minimum, tri[:, k], np.arccos(np.clip(cosine_high[:, k], -1, 1)))
        np.add.at(maximum, tri[:, k], np.arccos(np.clip(cosine_low[:, k], -1, 1)))
    return (minimum <= 2 * np.pi) & (maximum >= 2 * np.pi)


violations = {str(eps): int((interior & ~feasible(eps)).sum()) for eps in [.001, .005, .01, .02, .05, .1]}
lo, hi = np.zeros(len(pos)), np.full(len(pos), .9)
for _ in range(35):
    midpoint = (lo + hi) / 2; ok = feasible(midpoint)
    hi = np.where(ok, midpoint, hi); lo = np.where(ok, lo, midpoint)
worst = int(np.flatnonzero(interior)[np.argmax(hi[interior])])
after = {str(p): sha(p) for p in [INPUT, EMBEDDING]}; assert before == after
result = {
    'status': 'REJECTED LOCAL PLANAR EMBEDDING; no cloth rest array promoted',
    'inputs_before': before, 'inputs_after': after, 'recipe_sha256': sha(__file__),
    'region_distortion': summaries, 'largest_initial_native_prestrain_edges': largest,
    'local_candidate_refusal': {
        'proposed_diagnostic_caps_only': {'initial_abs_edge_strain_p95': .02, 'p99': .05, 'maximum': .10,
                                           'minimum_signed_area_ratio': .05, 'nonpositive_faces': 0},
        'violated': ['p95', 'p99', 'maximum', 'minimum_signed_area_ratio'],
        'caps_limit': 'Conservative screening criteria, not an author requirement, fabric calibration or production acceptance.',
        'minimum_signed_area_ratio': float(area_ratio.min()), 'nonpositive_faces': int((area_ratio <= 0).sum()),
        'faces_below_area_fraction005': int((area_ratio < .05).sum()),
    },
    'optimistic_intrinsic_necessary_condition': {'violation_counts_by_uniform_edge_error_bound': violations,
        'maximum_local_lower_bound': float(hi[worst]), 'vertex': worst,
        'row_column': [int(row[worst]), int(col[worst])],
        'limit': 'Necessary interval condition only. At leastone edge around this vertex must change more than2.752% for a valid single flat panel. No global optimizer minimum is established; passing the interval bound does not prove flattenability.'},
    'native_blender_jobs': 0, 'source_scene_writes': 0, 'raw_array_copies': 0,
}
output = EXTERNAL / 'REST_METRIC_SUPPLEMENT.json'; assert not output.exists()
output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'output': str(output), 'sha256': sha(output), 'necessity': result['optimistic_intrinsic_necessary_condition']}, indent=2))
