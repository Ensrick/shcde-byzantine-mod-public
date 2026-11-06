"""Stage exact evaluated snapshots before linking any derived scene objects.

The frozen tiled snapshot/coordinates/materials and rendering are inherited.
Only NativeCapture.snapshot is replaced through an explicit C3 MRO insertion;
there is no global monkeypatch or persistent RNA cache across scene loading.
Native timing and output qualification are separate from this source adapter.
"""
import importlib.util
from pathlib import Path

import bpy
import numpy as np


HERE = Path(__file__).resolve().parent
SPEED = HERE.parent / 'cataphract-export-speed-20261029'
spec = importlib.util.spec_from_file_location('cat_fast_snapshot_efficient', SPEED / 'efficient_capture.py')
efficient = importlib.util.module_from_spec(spec)
spec.loader.exec_module(efficient)
native = efficient.speed_capture.cache.frozen.Capture


def _world_geometry(mesh, matrix):
    """Same float64 vertex/world and int32 triangle calculation as gear_kit."""
    points = np.empty(len(mesh.vertices) * 3)
    mesh.vertices.foreach_get('co', points)
    world = np.array(matrix)
    points = points.reshape(-1, 3) @ world[:3, :3].T + world[:3, 3]
    mesh.calc_loop_triangles()
    triangles = np.empty(len(mesh.loop_triangles) * 3, dtype=np.int32)
    mesh.loop_triangles.foreach_get('vertices', triangles)
    return points, triangles.reshape(-1, 3)


class StagedNativeCapture(native):
    """Replace only the dirty-graph-sensitive native snapshot implementation."""

    def world_geometry(self, mesh, matrix):
        """Instance opt-in seam; the default retains the original read helper."""
        return _world_geometry(mesh, matrix)

    def snapshot(self, frame):
        if self.clones or self.tiles or self.tile_geometry:
            raise RuntimeError('The inherited tile cleanup must precede native snapshot staging')
        self.matrices = {}; self.points = {}; self.triangles = {}
        for source in self.sources.values():
            source.hide_set(False); source.hide_viewport = False; source.hide_render = True
        self.session.update(frame)
        for case in self.cases.values():
            if case['advance']:
                case['advance'](frame)
        for source in self.sources.values():
            source.hide_render = True
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        staged, objects = [], []
        protected_meshes = {mesh.as_pointer() for mesh in bpy.data.meshes}
        owned_meshes = set()
        maximum = self.maximum
        try:
            # Do not create/link clone objects here: each link invalidates the
            # dependency graph used to evaluate the following source actor.
            for name, source in self.sources.items():
                evaluated = source.evaluated_get(graph)
                matrix = evaluated.matrix_world.copy()
                mesh = bpy.data.meshes.new_from_object(
                    evaluated, preserve_all_data_layers=True, depsgraph=graph)
                pointer = mesh.as_pointer()
                if pointer in protected_meshes or pointer in owned_meshes or mesh.users != 0:
                    raise RuntimeError('Snapshot must own a new, unused evaluated mesh')
                owned_meshes.add(pointer)
                staged.append((name, mesh, matrix))  # Own it before geometry guards.
                original = evaluated.to_mesh()
                try:
                    expected, triangles = self.world_geometry(original, matrix)
                finally:
                    evaluated.to_mesh_clear()
                actual, copied_triangles = self.world_geometry(mesh, matrix)
                if expected.shape != actual.shape or not np.array_equal(triangles, copied_triangles):
                    raise RuntimeError(('Native source/snapshot topology mismatch', name))
                error = float(np.max(np.abs(expected - actual))) if len(actual) else 0.
                if not np.isfinite(error) or error >= 4e-6:
                    raise RuntimeError(('Native source/snapshot mismatch', name, error))
                maximum = max(maximum, error)
                # Retain source-space evidence until the clone RNA guard;
                # copy error and assignment error must not be tested apart
                # against different baselines and hide an excessive total.
                self.points[name] = expected
                self.triangles[name] = triangles
            coordinates = {key: source.matrix_world.copy()
                           for key, (source, _) in self.coordinates.items()}
            # All source reads are finished before the first scene mutation.
            for name, mesh, matrix in staged:
                clone = bpy.data.objects.new('CAT_Posed_Snapshot', mesh)
                objects.append(clone)
                self.s.collection.objects.link(clone)
                clone.matrix_world = matrix.copy()
            # Match the frozen producer's post-DG publication boundary while
            # retaining all source reads before links and one owned refresh.
            self.s.view_layers[0].update()
            for (name, mesh, _), clone in zip(staged, objects):
                # Blender decomposes assigned object matrices. The frozen
                # producer publishes the actual RNA readback and guards the
                # resulting world geometry, not the pre-assignment matrix.
                readback = clone.matrix_world.copy()
                actual, copied_triangles = self.world_geometry(mesh, readback)
                expected, triangles = self.points[name], self.triangles[name]
                if expected.shape != actual.shape or not np.array_equal(triangles, copied_triangles):
                    raise RuntimeError(('Native clone RNA topology mismatch', name))
                error = float(np.max(np.abs(expected - actual))) if len(actual) else 0.
                if not np.isfinite(error) or error >= 4e-6:
                    raise RuntimeError(('Native clone RNA snapshot mismatch', name, error))
                maximum = max(maximum, error)
                self.clones[name] = clone
                self.matrices[name] = readback
                self.points[name] = actual
        except BaseException:
            for clone in reversed(objects):
                bpy.data.objects.remove(clone, do_unlink=True)
            for _, mesh, _ in reversed(staged):
                if mesh.as_pointer() in protected_meshes or mesh.users != 0:
                    raise RuntimeError('Refuse snapshot rollback of source or externally used mesh')
                bpy.data.meshes.remove(mesh)
            self.clones = {}; self.matrices = {}; self.points = {}; self.triangles = {}
            raise
        self.maximum = maximum
        self.coordinate_matrices = coordinates
        self.phase = frame
        self.face = None


class LowMemoryCapture(efficient.LowMemoryCapture, StagedNativeCapture):
    """Keep the frozen TiledCapture.snapshot and substitute its native parent."""
    pass


assert LowMemoryCapture.__mro__.index(efficient.speed_capture.cache.frozen.TiledCapture) < \
       LowMemoryCapture.__mro__.index(StagedNativeCapture)
