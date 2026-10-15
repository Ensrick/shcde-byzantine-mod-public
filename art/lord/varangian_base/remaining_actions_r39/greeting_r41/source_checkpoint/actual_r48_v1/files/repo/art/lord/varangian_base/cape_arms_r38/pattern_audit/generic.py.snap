"""Exact oriented triangle-array contract for R38's1413-vertex tailored pattern."""
import hashlib
import numpy as np


def canonical(triangles):
    value = np.asarray(triangles)
    assert value.shape == (2629, 3) and np.issubdtype(value.dtype, np.integer)
    assert value.min() >= 0 and value.max() < 1413
    assert np.all(np.diff(np.sort(value, axis=1), axis=1) > 0)
    value = value.astype(np.int64)
    starts = np.argmin(value, axis=1)
    value = np.take_along_axis(value, (starts[:, None] + np.arange(3)) % 3, axis=1)
    return np.ascontiguousarray(value[np.lexsort((value[:, 2], value[:, 1], value[:, 0]))])


def digest(triangles):
    return hashlib.sha256(canonical(triangles).tobytes()).hexdigest()


def require_exact(actual, prescribed):
    assert np.array_equal(canonical(actual), canonical(prescribed)), 'Triangle IDs/multiplicity/winding differ from frozen pattern'


def unrestricted_canonical(triangles):
    value = np.asarray(triangles, dtype=np.int64)
    assert value.ndim == 2 and value.shape[1] == 3 and len(value) > 0
    assert np.all(np.diff(np.sort(value, axis=1), axis=1) > 0)
    starts = np.argmin(value, axis=1)
    value = np.take_along_axis(value, (starts[:, None] + np.arange(3)) % 3, axis=1)
    return np.ascontiguousarray(value[np.lexsort((value[:, 2], value[:, 1], value[:, 0]))])


def paired_crossings(a, b):
    """Same inclusive two-sided Moller predicate as frozen triangle_contact, paired only.

    Candidate pairs come from native BVH bounds. Coplanar/inside-volume contacts
    remain excluded by the original det threshold; this is not a new certificate.
    """
    assert a.shape == b.shape and a.ndim == 3 and a.shape[1:] == (3, 3)
    assert np.isfinite(a).all() and np.isfinite(b).all()
    hit = np.zeros(len(a), dtype=bool)
    for t, u in ((a, b), (b, a)):
        e1, e2 = u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]
        for j, k in ((0, 1), (1, 2), (2, 0)):
            direction = t[:, k] - t[:, j]
            pv = np.cross(direction, e2)
            determinant = np.einsum('ij,ij->i', e1, pv)
            inverse = np.divide(1., determinant, out=np.zeros_like(determinant), where=np.abs(determinant) > 1e-12)
            tv = t[:, j] - u[:, 0]
            bary_u = np.einsum('ij,ij->i', tv, pv) * inverse
            qv = np.cross(tv, e1)
            bary_v = np.einsum('ij,ij->i', direction, qv) * inverse
            parameter = np.einsum('ij,ij->i', e2, qv) * inverse
            hit |= ((np.abs(determinant) > 1e-12) & (bary_u >= -1e-7) &
                    (bary_v >= -1e-7) & (bary_u + bary_v <= 1 + 1e-7) &
                    (parameter >= -1e-7) & (parameter <= 1 + 1e-7))
    return hit
