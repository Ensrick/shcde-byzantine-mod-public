"""Subdivide the two local greeting cape panels at the helmet rim."""

import numpy as np


VERTEX_COUNT = 1413
FACE_COUNT = 2629
PARENT_IDS = (1437, 1438)
PARENT_CORNERS = ((260, 42, 43), (44, 260, 43))
PIN_IDS = (5, 6, 23, 24, 25, 26, 42, 43)

# Mid-surface crossings against the same helmet in the approved R43 and
# Trial7 archives place the three new simulation points in this region.
BOUNDARY_FRACTION_42_TO_43 = 0.575
NEW_VERTEX_WEIGHTS = (
    (0.0, 1.0 - BOUNDARY_FRACTION_42_TO_43, BOUNDARY_FRACTION_42_TO_43),
    (0.17, 0.225, 0.605),
    (0.19, 0.255, 0.555),
)


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _boundary_edges(faces):
    directed = np.column_stack((faces.ravel(), np.roll(faces, -1, axis=1).ravel()))
    edges, ids, counts = np.unique(
        np.sort(directed, axis=1), axis=0, return_inverse=True, return_counts=True,
    )
    _require(np.all(edges[:, 0] != edges[:, 1]) and np.all(counts <= 2),
             "Cape edges are not a triangular manifold")
    signs = np.where(directed[:, 0] < directed[:, 1], 1, -1)
    balance = np.bincount(ids, weights=signs, minlength=len(edges))
    _require(np.all(balance[counts == 2] == 0), "Adjacent cape faces disagree on winding")
    boundary = edges[counts == 1]
    vertices, degree = np.unique(boundary, return_counts=True)
    _require(len(vertices) == len(boundary) and np.all(degree == 2),
             "Cape boundary does not form closed loops")
    return {tuple(edge) for edge in boundary.tolist()}


def _check_coverage(original, refined, name):
    """Check that oriented triangles cover exactly one original face."""
    original_normal = np.cross(original[1] - original[0], original[2] - original[0])
    refined_normals = np.cross(refined[:, 1] - refined[:, 0], refined[:, 2] - refined[:, 0])
    _require(np.all(refined_normals @ original_normal > 0),
             f"Degenerate or reversed cape child in {name}")
    _require(np.allclose(refined_normals.sum(axis=0), original_normal, rtol=1e-9, atol=1e-12),
             f"Cape children do not cover their parent in {name}")


def refine(positions, rest_flat, faces, uv, pins):
    """Return simulated and rest points, oriented faces and UVs with parent provenance.

    ``uv`` contains a separate UV for each face corner in face order. The
    ``parent_face`` array maps every returned child to its input face index.
    ``new_vertex_parent_face`` and ``new_vertex_barycentric`` describe the
    three new vertices in append order. Each coordinate triple uses its
    original parent's corner order.
    """
    positions = np.asarray(positions, dtype=np.float64)
    rest_flat = np.asarray(rest_flat, dtype=np.float64)
    faces = np.asarray(faces)
    uv = np.asarray(uv, dtype=np.float64)
    pins = np.asarray(pins)
    for name, points in (("prepared placement", positions), ("rest pattern", rest_flat)):
        _require(points.shape == (VERTEX_COUNT, 3) and np.all(np.isfinite(points)),
                 f"Unexpected cape point array in {name}")
    _require(faces.shape == (FACE_COUNT, 3) and np.issubdtype(faces.dtype, np.integer),
             "Unexpected cape face array")
    _require(int(faces.min()) == 0 and int(faces.max()) == VERTEX_COUNT - 1,
             "Cape face indices are out of range")
    _require(uv.shape == (3 * FACE_COUNT, 2) and np.all(np.isfinite(uv)),
             "Expected one finite UV per cape face corner")
    _require(np.array_equal(pins, PIN_IDS), "Unexpected cape pins")

    parents = np.array(PARENT_IDS)
    corners = faces[parents]
    _require(np.array_equal(corners, PARENT_CORNERS), "Unexpected cape rim fan or winding")
    old_boundary = _boundary_edges(faces)
    _require(len(old_boundary) == 195 and (42, 43) in old_boundary,
             "Unexpected cape rim boundary")

    rim, first_inner, second_inner = range(VERTEX_COUNT, VERTEX_COUNT + 3)
    vertex_parents = np.array((parents[0], parents[0], parents[1]))
    weights = np.asarray(NEW_VERTEX_WEIGHTS)
    parent_vertices = faces[vertex_parents]
    new_positions = np.vstack((positions, np.einsum("ij,ijk->ik", weights, positions[parent_vertices])))
    new_rest = np.vstack((rest_flat, np.einsum("ij,ijk->ik", weights, rest_flat[parent_vertices])))

    children = (
        ((260, 42, first_inner), (42, rim, first_inner),
         (rim, 43, first_inner), (43, 260, first_inner)),
        ((44, 260, second_inner), (260, 43, second_inner), (43, 44, second_inner)),
    )
    new_faces = np.vstack((faces, children[0][1:], children[1][1:]))
    new_faces[parents] = (children[0][0], children[1][0])
    parent_face = np.concatenate((np.arange(FACE_COUNT), np.repeat(parents, (3, 2))))

    # Inherit UVs face by face so source seam corners retain independent UVs.
    old_uv = uv.reshape(FACE_COUNT, 3, 2)
    new_uv = np.concatenate((old_uv, np.empty((5, 3, 2))))
    for parent in parents:
        child_ids = np.flatnonzero(parent_face == parent)
        uv_by_vertex = dict(zip(faces[parent], old_uv[parent]))
        for sample in np.flatnonzero(vertex_parents == parent):
            uv_by_vertex[VERTEX_COUNT + sample] = weights[sample] @ old_uv[parent]
        for child in child_ids:
            new_uv[child] = [uv_by_vertex[vertex] for vertex in new_faces[child]]
        child_faces = new_faces[child_ids]
        _check_coverage(positions[faces[parent]], new_positions[child_faces], "prepared placement")
        _check_coverage(rest_flat[faces[parent]], new_rest[child_faces], "rest pattern")

    expected_boundary = old_boundary - {(42, 43)} | {(42, rim), (43, rim)}
    new_boundary = _boundary_edges(new_faces)
    _require(new_boundary == expected_boundary, "Refinement changed an unrelated cape boundary")
    return {
        "positions": new_positions,
        "rest_flat": new_rest,
        "faces": new_faces,
        "triangles": new_faces.copy(),
        "uv": new_uv.reshape(-1, 2),
        "pins": pins.copy(),
        "parent_face": parent_face,
        "new_vertex_parent_face": vertex_parents,
        "new_vertex_barycentric": weights,
        "boundary_count": len(new_boundary),
    }
