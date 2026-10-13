"""Oriented fixed0-to2 connectivity; vertex rotation/face order invariant."""
import numpy as np
import contact_gate_uniform as cg

GATE_SHA = '6d191f57d193567fc79f6e90134e94842f376d1aad7ab2b20af3ad630fcddd3d'

def canonical_oriented_triangles(triangles):
    """Return int64 triangles cyclically rotated and lexsorted, preserving winding."""
    cg.require(cg.sha(cg.__file__) == GATE_SHA, 'Frozen bilinear gate changed')
    value = np.asarray(triangles)
    cg.require(value.ndim == 2 and value.shape[1] == 3 and len(value) > 0
               and np.issubdtype(value.dtype, np.integer) and value.min() >= 0,
               'Invalid triangle connectivity')
    cg.require(np.all(np.diff(np.sort(value, axis=1), axis=1) > 0), 'Repeated vertex within triangle connectivity')
    value = value.astype(np.int64)
    starts = np.argmin(value, axis=1)
    rotated = np.take_along_axis(value, (starts[:, None]+np.arange(3)) % 3, axis=1)
    order = np.lexsort((rotated[:, 2], rotated[:, 1], rotated[:, 0]))
    return np.ascontiguousarray(rotated[order], dtype=np.int64)

def connectivity_sha256(triangles):
    """SHA over canonical oriented int64 rows using frozen array_sha dtype/shape prefix."""
    return cg.array_sha(canonical_oriented_triangles(triangles))

def fixed_triangles_from_quads(faces):
    """Independent prescribed quad split [0,1,2]+[0,2,3], not Blender's evaluated split."""
    faces = np.asarray(faces)
    cg.require(faces.shape == (3132, 4) and np.issubdtype(faces.dtype, np.integer)
               and faces.min() >= 0 and faces.max() < 3256
               and np.all(np.diff(np.sort(faces, axis=1), axis=1) > 0), 'Incomplete/invalid uniform input quads')
    return np.stack([faces[:, [0, 1, 2]], faces[:, [0, 2, 3]]], axis=1).reshape(-1, 3).astype(np.int64)

def require_fixed_connectivity(triangles, faces, label='fixed native fabric'):
    expected = canonical_oriented_triangles(fixed_triangles_from_quads(faces))
    actual = canonical_oriented_triangles(triangles)
    cg.require(np.array_equal(actual, expected), label+': triangle connectivity/winding differs from fixed0-to2 input')
    return {'status': 'EXACT ORIENTED FIXED0_TO2', 'triangles': len(actual),
            'triangle_connectivity_sha256': cg.array_sha(actual),
            'policy': 'Cyclic triangle vertex rotation and triangle list ordering are ignored; diagonal, vertex IDs, multiplicity and winding are exact'}
