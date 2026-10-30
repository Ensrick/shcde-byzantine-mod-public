"""Hypothesis: batch-delete only prior temporary snapshots; inherit all native math."""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT / 'runtime/cataphract-low-memory-pilot-20261029/cache_capture.py'
spec = importlib.util.spec_from_file_location('cat_speed_base_cache_capture', BASE)
cache = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cache)
import bpy


class LowMemoryCapture(cache.LowMemoryCapture):
    """Only cleanup changes; bulk_cleanup=False is the exact inherited control."""
    bulk_cleanup = True

    def clear_tiles(self):
        if not self.bulk_cleanup:
            return super().clear_tiles()
        if not hasattr(self, '_speed_original_objects'):
            if self.tiles or self.tile_geometry or self.clones:
                raise RuntimeError('Bulk cleanup must be enabled before the first snapshot')
            # The first clear precedes creation of any pose/tile snapshots.
            self._speed_original_objects = {value.as_pointer() for value in bpy.data.objects}
            self._speed_original_meshes = {value.as_pointer() for value in bpy.data.meshes}
            return super().clear_tiles()
        objects, meshes, object_ids, mesh_ids = [], [], set(), set()
        references = {}
        def add_object(value, collection):
            pointer = value.as_pointer()
            if not isinstance(value, bpy.types.Object) or value.type != 'MESH' or pointer in self._speed_original_objects or pointer in object_ids:
                raise RuntimeError('Refuse nonunique, non-mesh or original cleanup object')
            if tuple(value.users_collection) != (collection,) or value.users != 1:
                raise RuntimeError('Temporary cleanup object has external ownership')
            object_ids.add(pointer); objects.append(value)
            data = value.data.as_pointer()
            references[data] = references.get(data, 0) + 1
        for key, group in self.tiles.items():
            for value in group.values(): add_object(value, self.tile_collections[key])
        for value in self.clones.values(): add_object(value, self.s.collection)
        for value in [entry[0] for entry in self.tile_geometry.values()] + [value.data for value in self.clones.values()]:
            pointer = value.as_pointer()
            if not isinstance(value, bpy.types.Mesh) or pointer in self._speed_original_meshes or pointer in mesh_ids:
                raise RuntimeError('Refuse nonunique, non-mesh or original cleanup data')
            if value.users != references.get(pointer, 0) or value.users < 1:
                raise RuntimeError('Temporary cleanup mesh has external or missing users')
            mesh_ids.add(pointer); meshes.append(value)
        if set(references) != mesh_ids:
            raise RuntimeError('Temporary object data does not match the exact owned mesh set')
        # Preflight has not removed anything. Delete objects first, then prove
        # every exact derived mesh is unused before the separate data removal.
        if objects:
            bpy.data.batch_remove(ids=tuple(objects))
        if any(value.users != 0 for value in meshes):
            raise RuntimeError('Derived mesh still has a live user after object removal')
        if meshes:
            bpy.data.batch_remove(ids=tuple(meshes))
        self.tiles = {}; self.tile_geometry = {}; self.clones = {}
