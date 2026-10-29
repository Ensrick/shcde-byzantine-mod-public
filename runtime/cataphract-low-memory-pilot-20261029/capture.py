"""One-group candidate over frozen native render/crop/packet implementation.

Load this file under a unique importlib module name. The frozen exporter itself
uses the module name `capture`; do not replace that module with this adapter.
No renderer, source asset, image size, sample count or packet math is changed.
"""
from pathlib import Path
import importlib.util
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FROZEN = ROOT / 'art/cataphract/production/full_variants_20261028'
sys.path.insert(0, str(FROZEN))
import bpy
import numpy as np
import tiled_capture as frozen
from capture import Capture as NativeCapture
from image_reuse import Images

assert Path(frozen.__file__).resolve() == FROZEN / 'tiled_capture.py'
assert Path(sys.modules[NativeCapture.__module__].__file__).resolve() == FROZEN / 'capture.py'
_spec = importlib.util.spec_from_file_location('cataphract_low_memory_policy', HERE / 'policy.py')
_policy = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_policy)


class LowMemoryCapture(frozen.TiledCapture):
    """Keep original cases/poses, but stage only the currently rendered tile group."""

    def __init__(self, *args, **kwargs):
        self._group = _policy.GroupResidency()
        self._image_reports = []
        self._owned_objects = []
        self._owned_meshes = []
        self._owned_light_data = []
        self._owned_collections = []
        self._owned_materials = []
        with _policy.ScopedImageBuffers(frozen.n, Images) as images:
            super().__init__(*args, **kwargs)
        self._image_reports.append(dict(stage='construction', **images.report()))

    def _release_tiles(self):
        # Track ownership at allocation, including a partly constructed group.
        # Never clear source datablocks, source materials or unrelated scenes.
        for ob in reversed(self._owned_objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        self._owned_objects.clear()
        for mesh in self._owned_meshes:
            assert mesh.users == 0, 'Derived tile mesh still has an unexpected user'
            bpy.data.meshes.remove(mesh)
        self._owned_meshes.clear()
        for material in self._owned_materials:
            assert material.users == 0, 'Derived tile material still has an unexpected user'
            bpy.data.materials.remove(material)
        self._owned_materials.clear()
        for data in self._owned_light_data:
            assert data.users == 0, 'Derived light data still has an unexpected user'
            bpy.data.lights.remove(data)
        self._owned_light_data.clear()
        for collection in self._owned_collections:
            bpy.data.collections.remove(collection, do_unlink=True)
        self._owned_collections.clear()
        self.tiles = {}
        self.tile_geometry = {}
        self.tile_lights = {}
        self.tile_collections = {}
        self.tile_mats = {}
        assert not self.tile_coords, 'Frozen exporter unexpectedly created per-tile coordinate objects'

    def release_group(self):
        self._group.clear(self._release_tiles)

    def clear_tiles(self):
        self.release_group()

    def tile_material(self, key, source):
        pointer = source.as_pointer()
        if pointer in self.tile_mats:
            return super().tile_material(key, source)
        # The frozen method can fail after material.copy(). Retain that new
        # datablock in finally, so failed group construction still owns cleanup.
        with _policy.TrackedMaterialCopies(bpy.data.materials, lambda: self.materials.values(), self._owned_materials):
            return super().tile_material(key, source)

    def _build_tiles(self, keys):
        # Same slot/coordinate/light construction as frozen TiledCapture.snapshot;
        # only its outer case iteration is limited to this group.
        for key in keys:
            case = self.cases[key]
            collection = bpy.data.collections.new('CAT_Light_Context_' + key)
            self._owned_collections.append(collection)
            self.s.collection.children.link(collection)
            self.tile_collections[key] = collection
            lights = []
            self.tile_lights[key] = lights
            for source in self.source_lights:
                light = source.copy()
                self._owned_objects.append(light)
                data = source.data.copy()
                self._owned_light_data.append(data)
                light.data = data
                self.s.collection.objects.link(light)
                light.light_linking.receiver_collection = collection
                light.light_linking.blocker_collection = collection
                light.hide_render = True
                lights.append(light)
            objects = {}
            self.tiles[key] = objects
            for name in case['objects']:
                source = self.clones[name]
                ob = source.copy()
                self._owned_objects.append(ob)
                pairs = [self.tile_material(key, m) if m else (None, None) for m in case['slots'][name]]
                geometry_key = (source.data.as_pointer(), tuple(m[0].as_pointer() if m[0] else 0 for m in pairs))
                if geometry_key not in self.tile_geometry:
                    mesh = source.data.copy()
                    self._owned_meshes.append(mesh)
                    assert len(mesh.materials) == len(pairs), 'Native slot count changed'
                    indices = np.empty(len(mesh.polygons), np.int32)
                    mesh.polygons.foreach_get('material_index', indices)
                    for i, (material, _) in enumerate(pairs):
                        mesh.materials[i] = material
                    actual = np.empty_like(indices)
                    mesh.polygons.foreach_get('material_index', actual)
                    assert np.array_equal(indices, actual), 'Native face material indices changed'
                    self.tile_geometry[geometry_key] = (mesh, [m[0] for m in pairs], [m[1] for m in pairs])
                ob.data = self.tile_geometry[geometry_key][0]
                collection.objects.link(ob)
                ob.hide_render = True
                ob.hide_set(False)
                for slot in ob.material_slots:
                    slot.link = 'DATA'
                objects[name] = ob

    def prepare_group(self, keys):
        assert self.phase is not None, 'Snapshot a native phase before staging a group'
        return self._group.prepare(keys, self.cases, self._build_tiles, self._release_tiles)

    def snapshot(self, frame):
        self.release_group()
        NativeCapture.snapshot(self, frame)
        # This is the frozen coordinate-attribute calculation, before tile copies.
        needed = {name: set() for name in self.clones}
        for case in self.cases.values():
            for name, slots in case['slots'].items():
                for source in slots:
                    if source:
                        for node in self.material(source).node_tree.nodes:
                            if node.type == 'TEX_COORD' and node.object and node.outputs['Object'].is_linked:
                                needed[name].add(self.coordinate_by_copy[node.object.as_pointer()])
        for name, keys in needed.items():
            for coord_key in keys:
                inverse = np.array(self.coordinate_matrices[coord_key].inverted())
                points = self.points[name] @ inverse[:3, :3].T + inverse[:3, 3]
                attribute = self.clones[name].data.attributes.new('CAT_Native_Coord_' + str(coord_key), 'FLOAT_VECTOR', 'POINT')
                attribute.data.foreach_set('vector', points.astype(np.float32).ravel())

    def batch(self, keys, face):
        self.prepare_group(keys)
        # All lighting, bounds, ordering, AOV extraction and packet bytes stay in
        # the frozen method. Root's group-outer/facing-inner loop avoids 24 builds.
        return super().batch(keys, face)

    def _release_snapshots(self):
        source_meshes = {o.data.as_pointer() for o in self.sources.values() if o.type == 'MESH'}
        for ob in self.clones.values():
            data = ob.data
            assert data.as_pointer() not in source_meshes, 'Snapshot aliases an original source mesh'
            bpy.data.objects.remove(ob, do_unlink=True)
            assert data.users == 0, 'Derived snapshot mesh still has an unexpected user'
            bpy.data.meshes.remove(data)
        self.clones = {}

    def verify(self):
        self.release_group()
        self._release_snapshots()
        with _policy.ScopedImageBuffers(frozen.n, Images) as images:
            result = NativeCapture.verify(self)
        self._image_reports.append(dict(stage='source-close', **images.report()))
        result['low_memory_candidate'] = self.diagnostics()
        return result

    def diagnostics(self):
        return dict(policy='one-group-clean-packed-cache-eviction-v1',
                    groups=self._group.report(), image_scopes=self._image_reports,
                    current_tile_objects=len(self._owned_objects), current_tile_meshes=len(self._owned_meshes),
                    current_tile_materials=len(self._owned_materials),
                    render_math_changed=False, source_assets_changed=False,
                    native_quality_and_peak_memory_verified=False)
