"""Opt-in typed RNA coordinate reads, with unchanged float64 world mathematics.

This helper does not evaluate or change a mesh, create Blender IDs, lower
precision after the read, or install a snapshot override. Actual Blender
equivalence must be qualified before composing the mixin with a capture.
"""
import numpy as np


def world_geometry(mesh, matrix):
    """Read native float coordinates in bulk, then retain original double math."""
    native_points = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get('co', native_points)
    points = native_points.astype(np.float64)
    world = np.array(matrix)
    points = points.reshape(-1, 3) @ world[:3, :3].T + world[:3, 3]
    mesh.calc_loop_triangles()
    triangles = np.empty(len(mesh.loop_triangles) * 3, dtype=np.int32)
    mesh.loop_triangles.foreach_get('vertices', triangles)
    return points, triangles.reshape(-1, 3)


class NativeFloatGeometrySnapshot:
    """Explicit MRO opt-in after the staged capture exposes its instance hook.

    No constructor, source monkeypatch or global helper replacement. The frozen
    staged capture currently calls its module helper, so this mixin alone does
    not activate the candidate until the separately reviewed hook is present.
    """
    world_geometry = staticmethod(world_geometry)
