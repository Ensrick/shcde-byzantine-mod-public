"""Exact, narrow negative proof for noncoplanar BVH candidates.

This never grants a holding exemption. Only two nondegenerate plane-cut
segments separated by a strictly positive exact interval gap return a proof.
All other relations remain unproved. Original binary64 coordinates are used
without epsilon, rounding, coordinate movement or source-class expansion.
"""
from fractions import Fraction
import functools
import hashlib
import math
import struct
import time

import numpy as np

_OLD_COUNTERS = ('calls', 'single_point_exact_attempts', 'proved_positive_rescues',
                 'unproved_preserved')
_NEW_COUNTERS = ('separation_exact_attempts', 'proved_disjoint',
                 'unproved_separation')


def _stats(stats):
    assert isinstance(stats, dict), 'Original shared diagnostic dictionary required'
    for key in _NEW_COUNTERS:
        stats.setdefault(key, 0)
    for key in _OLD_COUNTERS + _NEW_COUNTERS:
        assert type(stats[key]) is int and stats[key] >= 0, ('Invalid exact budget counter', key)
    for key in ('exact_seconds', 'maximum_exact_seconds'):
        value = stats[key]
        assert type(value) in (int, float) and math.isfinite(value) and value >= 0, ('Invalid exact budget time', key)
    return stats


def check_shared_budget(stats, *, before_attempt=False):
    """The original positive and new negative proof paths share ONE budget."""
    _stats(stats)
    attempts = stats['single_point_exact_attempts'] + stats['separation_exact_attempts']
    assert attempts < 10000 if before_attempt else attempts <= 10000, 'Shared exact-contact attempt budget exhausted'
    assert stats['exact_seconds'] < 30., 'Shared exact-contact time budget exhausted'
    assert stats['maximum_exact_seconds'] < .5, 'Exact-contact per-attempt time budget exhausted'


def bind_shared_budget(original_points):
    """Keep V3 untouched and its diagnostics object identical.

    The conservative precheck also refuses normal point queries after the
    combined fallback budget is exhausted. No 10001st exact attempt can run.
    """
    stats = original_points.diagnostics
    check_shared_budget(stats)

    @functools.wraps(original_points)
    def points(a, b):
        check_shared_budget(stats, before_attempt=True)
        result = original_points(a, b)
        check_shared_budget(stats)
        return result

    points.diagnostics = stats
    return points


def _snapshot(a, b):
    values = []
    for triangle in (a, b):
        array = np.asarray(triangle)
        if array.shape != (3, 3) or array.dtype.kind != 'f' or array.dtype.itemsize > 8:
            raise ValueError('Two finite floating-point 3x3 triangles required')
        value = tuple(float(v) for v in array.flat)
        if not all(math.isfinite(v) for v in value):
            raise ValueError('Nonfinite triangle coordinate')
        values.extend(value)
    values = tuple(values)
    # Float16/32 inputs are promoted exactly, never rounded to a coarser type.
    return values, struct.pack('<18d', *values)


def input_sha256(a, b):
    """Bind both complete ordered triangles, including signed-zero bit patterns."""
    return hashlib.sha256(_snapshot(a, b)[1]).hexdigest()


def _sub(a, b): return tuple(x - y for x, y in zip(a, b))
def _dot(a, b): return sum(x * y for x, y in zip(a, b))
def _cross(a, b):
    return (a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0])


def _rational(value):
    return {'numerator_hex': hex(value.numerator), 'denominator_hex': hex(value.denominator)}


def _strict_separation(values):
    triangles = tuple(tuple(tuple(Fraction.from_float(values[k+i*3+j]) for j in range(3))
                            for i in range(3)) for k in (0, 9))
    a, b = triangles
    na = _cross(_sub(a[1], a[0]), _sub(a[2], a[0]))
    nb = _cross(_sub(b[1], b[0]), _sub(b[2], b[0]))
    if not _dot(na, na) or not _dot(nb, nb):
        return None
    direction = _cross(na, nb)
    if not any(direction):  # Parallel/coplanar stays unproved.
        return None
    axis = max(range(3), key=lambda i: abs(direction[i]))

    def section(triangle, origin, normal):
        signed = [_dot(normal, _sub(p, origin)) for p in triangle]
        points = []
        for i in range(3):
            j = (i + 1) % 3
            if signed[i] == 0:
                points.append(triangle[i])
            if signed[i] * signed[j] < 0:
                t = signed[i] / (signed[i] - signed[j])
                points.append(tuple(x + t*(y-x) for x, y in zip(triangle[i], triangle[j])))
        return sorted(set(points), key=lambda p: p[axis])

    sa, sb = section(a, b[0], nb), section(b, a[0], na)
    # A point, empty section or ambiguous boundary is never a negative proof.
    if len(sa) != 2 or len(sb) != 2:
        return None
    ia, ib = (sa[0][axis], sa[-1][axis]), (sb[0][axis], sb[-1][axis])
    if ia[1] < ib[0]:
        left, right, upper, lower = 'a', 'b', ia[1], ib[0]
    elif ib[1] < ia[0]:
        left, right, upper, lower = 'b', 'a', ib[1], ia[0]
    else:  # Positive overlap, endpoint touch and tangency remain unproved.
        return None
    gap = lower - upper
    assert gap > 0
    return dict(schema='lord_r47_exact_disjoint/1', relation='STRICT_NONCOPLANAR_DISJOINT',
                arithmetic='Fraction.from_float of the original18 binary64 coordinates; no epsilon or rounding',
                nondegenerate_triangles=True, nonparallel_planes=True,
                plane_normals=[[ _rational(v) for v in n] for n in (na, nb)],
                common_line_direction=[_rational(v) for v in direction],
                interval_comparison=dict(axis=axis,
                    a=[_rational(v) for v in ia], b=[_rational(v) for v in ib],
                    ordered_left=left, ordered_right=right,
                    left_upper=_rational(upper), right_lower=_rational(lower),
                    strict_positive_gap=_rational(gap)))


def prove_disjoint(a, b, stats, *, clock=time.perf_counter):
    """Return a deterministic JSON proof, or None to retain the old refusal.

    Only call for an unresolved extractor result with fewer than two points. Timing
    remains solely in the shared statistics, never in the geometric proof.
    """
    values, payload = _snapshot(a, b)
    check_shared_budget(stats, before_attempt=True)
    stats['separation_exact_attempts'] += 1
    start = clock()
    proof = _strict_separation(values)
    elapsed = clock() - start
    assert math.isfinite(elapsed) and elapsed >= 0, 'Invalid exact-contact clock'
    stats['exact_seconds'] += elapsed
    stats['maximum_exact_seconds'] = max(stats['maximum_exact_seconds'], elapsed)
    check_shared_budget(stats)
    if _snapshot(a, b)[1] != payload:
        raise ValueError('Triangle inputs changed during exact separation')
    if proof is None:
        stats['unproved_separation'] += 1
        return None
    proof['input_sha256'] = hashlib.sha256(payload).hexdigest()
    proof['input_triangles_binary64'] = [[list(values[k+i*3:k+i*3+3]) for i in range(3)] for k in (0, 9)]
    stats['proved_disjoint'] += 1
    return proof
