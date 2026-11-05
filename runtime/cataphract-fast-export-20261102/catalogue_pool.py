"""Finite native pool over a sealed catalogue, without original actor loading.

The unchanged pool owns staging/render/crop/encoding. This adapter supplies its
source protocol from a directly loaded snapshot and explicit primary masks.
Imports remain asset-free until capture_class is called after START.
"""
from collections import OrderedDict
from types import SimpleNamespace

from render_catalog import RenderPiece


def need(value, message):
    if not value:
        raise RuntimeError(message)


def pointer(value):
    return value.as_pointer() if value is not None else 0


class CatalogueRenderCatalog:
    """Original logical aliases and sealed primary flags, never invented groups."""
    requires_pbr2x = True

    def __init__(self, capture):
        self.capture, self.phase, self.closed = capture, None, False

    def prepare_pose(self):
        need(not self.closed and self.phase is None and self.capture.phase is not None,
            "One current catalogue pose required")
        self.phase = self.capture.phase

    def _current(self):
        need(not self.closed and self.phase is not None and self.phase == self.capture.phase,
            "Catalogue render pieces cannot cross a pose boundary")

    def pieces(self, case_key, entry):
        self._current()
        cap = self.capture
        need(case_key in cap.input.case_bindings, "Unknown sealed catalogue case")
        rows = sorted(cap.input.case_bindings[case_key], key=lambda row: row.logical_name)
        return tuple(RenderPiece(row.logical_name, row.prototype, row.logical_name,
            tuple(cap.tile_material(entry, m)[0] if m is not None else None for m in row.materials),
            row.camera_visible, row.logical_name,
            ((row.logical_name, tuple(pointer(m) for m in row.materials)),)) for row in rows)

    def prepare_mesh(self, piece, mesh, case):
        self._current()
        self.capture._coordinate_attributes(piece.coordinate_source, mesh, case)

    def reset_transform(self, obj, piece):
        self.capture._reset_transform(obj, piece.facing_anchor)

    def borrowed_ids(self):
        return dict(objects={pointer(ob) for ob in self.capture.sources.values()},
            meshes={pointer(ob.data) for ob in self.capture.sources.values()})

    def release_pose(self):
        self.phase = None
        return dict(complete=True, remaining_owned_ids=0)

    def close(self):
        self.release_pose(); self.closed = True
        return dict(complete=True, remaining_owned_ids=0)

    def report(self):
        return dict(mode="sealed_catalogue_primary_masks", prepared_phase=self.phase,
            original_secondary_groups_serialized=False, owned_ids=0, quality_equivalence_verified=False)


class _MaterialCopySource:
    """Only the copier protocol requested by unchanged TILED.tile_material."""
    def __init__(self, snapshot, source):
        self.snapshot, self.source = snapshot, source

    def copy(self):
        return self.snapshot.copy_material(self.source)


class _SnapshotBridge:
    def __getattr__(self, name):
        return getattr(object.__getattribute__(self, "input"), name)

    def verify(self):
        result = self.input.verify()
        interner = getattr(self, "_exact_tile_materials", None)
        if interner is not None:
            interner.verify_records(self.input.bundle.manifest["fields"]["materials"],
                self.input.loader.materials)
        return result

    def diagnostics(self):
        return dict(compact_catalogue=True, original_actor_constructor_called=False,
            frozen_source_threads=1, working_render_threads=self.input.working_threads,
            quality_equivalence_verified=False)


class _CompactPool:
    full_source = True

    def __init__(self, snapshot, *, encoder, stage, max_contexts=32,
                 max_pixels=1024*1024, tile_width=1024, verify_reuse=False,
                 exact_tile_materials=False, preserve_geometry_cohorts=False):
        need(callable(encoder) and callable(stage) and type(max_contexts) is int
            and 1 <= max_contexts <= 32 and type(max_pixels) is int
            and 1 <= max_pixels <= 1024*1024 and type(tile_width) is int
            and 64 <= tile_width <= 2048 and type(verify_reuse) is bool
            and type(exact_tile_materials) is bool and type(preserve_geometry_cohorts) is bool,
            "Original finite pool encoder/context/film contract required")
        need(not preserve_geometry_cohorts or exact_tile_materials,
            "Original geometry cohorts require the exact-material interner")
        need(snapshot.phase == 96 and len(snapshot.color_case_order) == 74
            and len(snapshot.sources) == len(snapshot.clones) == 170,
            "Exact full phase96 compact snapshot required")
        self.input = snapshot
        self.preserve_geometry_cohorts = preserve_geometry_cohorts
        self._exact_tile_materials = None
        if exact_tile_materials:
            from exact_tile_materials import ExactTileMaterials
            self._exact_tile_materials = ExactTileMaterials(
                snapshot.bundle.manifest["fields"]["materials"], snapshot.loader.materials)
        self.max_contexts, self.max_pixels, self.tile_width = max_contexts, max_pixels, tile_width
        self.encode, self.stage, self.verify_reuse = encoder, stage, verify_reuse
        self.render_keys = tuple(snapshot.color_case_order)
        # These are explicitly adapter masks for the inherited projection path;
        # they do not claim to reconstruct descriptive secondary source groups.
        self.base_cases = {}
        for key in self.render_keys:
            rows = snapshot.case_bindings[key]
            self.base_cases[key] = dict(key=key, role="primary", advance=None,
                objects={row.logical_name for row in rows},
                groups={row.logical_name: "primary" if row.camera_visible else "occluder" for row in rows},
                slots={row.logical_name: tuple(row.materials) for row in rows})
        self.cases = dict(self.base_cases)
        self.entry_views = {key+"__face_"+str(face): (key, face)
            for key in self.render_keys for face in range(8)}
        self.original_clip_end = snapshot.cam.cam.data.clip_end
        self.tiles, self.tile_geometry, self.tile_lights, self.tile_mats = {}, OrderedDict(), {}, {}
        self._slots, self._mask_materials, self._shader_before = [], {}, {}
        self._native_face_matrices, self._prototypes = {}, snapshot.prototypes
        self._render_calls, self._reuse_checks, self._reuse_seconds = 0, 0, 0.
        self._owned = {kind: {} for kind in ("objects", "meshes", "lights", "collections")}
        self._registered = {kind: {} for kind in self._owned}
        self._protected = {kind: {pointer(item) for item in getattr(self._pool_module.bpy.data, kind)}
            for kind in self._owned}
        self._parking, self._closed = None, False
        self._cleanup_number, self._cleanup_records = 0, []
        self._max_objects = max(len(case["objects"]) for case in self.base_cases.values())
        self._mesh_limit = self.max_contexts*self._max_objects
        self.reader = self._pool_module.NativeFieldReader(lambda: self._pool_module.bpy.data.images,
            max_pixels=self.max_pixels)
        self.render_backend = None
        self.render_catalog = CatalogueRenderCatalog(self)
        self.render_catalog.prepare_pose()
        self._tile_context = SimpleNamespace(tile_mats=self.tile_mats,
            coordinate_by_copy=self.coordinate_by_copy, mask_mode="native",
            material=lambda source: _MaterialCopySource(self.input, self.material(source)))

    def tile_material(self, key, source):
        # Keep the authoritative shader rewrite verbatim. Registration happens
        # inside copy_material, before any subsequent rewrite can fail.
        if self._exact_tile_materials is not None:
            self.input.material(source)  # Existing strict original-ID protocol.
            source = self._exact_tile_materials.representative(source)
        return self._pool_module.TILED.tile_material(self._tile_context, key, source)

    def exact_tile_material_report(self):
        interner = self._exact_tile_materials
        return dict(enabled=False) if interner is None else interner.report()

    def _geometry_key(self, piece, colors):
        key = super()._geometry_key(piece, colors)
        if not self.preserve_geometry_cohorts:
            return key
        assignments = piece.logical_assignments
        need(type(assignments) is tuple and len(assignments) == 1
            and type(assignments[0]) is tuple and len(assignments[0]) == 2
            and assignments[0][0] == piece.key and type(assignments[0][1]) is tuple
            and all(type(p) is int and p >= 0 for p in assignments[0][1]),
            "Exact original logical material assignment required for geometry cohorts")
        return key+(assignments,)

    def _own(self, kind, item):
        result = super()._own(kind, item)
        self.input.own(kind, item)
        self._registered[kind][pointer(item)] = item
        return result

    def _retire_absent(self):
        live = {kind: {pointer(value) for value in getattr(self._pool_module.bpy.data, kind)}
            for kind in self._registered}
        removed = {kind: {p: item for p, item in rows.items() if p not in live[kind]}
            for kind, rows in self._registered.items()}
        if any(removed.values()):
            self.input.retire_deleted(removed, dict(complete=True, remaining_owned_ids=0,
                scope="Exact explicitly registered pool IDs confirmed absent after native cleanup"))
            for kind, rows in removed.items():
                for p in rows: self._registered[kind].pop(p)

    def _stage_pool(self, entries):
        return self._retiring_call(super()._stage_pool, entries)

    def _release_meshes(self, next_phase=None):
        return self._retiring_call(super()._release_meshes, next_phase)

    def _retiring_call(self, operation, *arguments):
        try:
            result = operation(*arguments)
        except BaseException as primary:
            try:
                self._retire_absent()
            except BaseException as cleanup:
                raise BaseExceptionGroup("Pool operation and explicit-ID retirement failed", [primary, cleanup])
            raise
        else:
            self._retire_absent()
            return result

    def snapshot(self, frame):
        need(frame == self.input.source_frame and self.phase == 96 and not self._closed,
            "Compact finite input cannot evaluate or change its sealed pose")
        return dict(complete=True, reused_immutable_input=True, phase=self.phase,
            source_frame=frame, source_evaluation_performed=False)

    def _release_snapshots(self):
        raise RuntimeError("Canonical borrowed snapshots must close through CatalogueSnapshot")

    def close(self):
        return self._retiring_call(super().close)

    def direct_reference(self, *args, **kwargs):
        raise RuntimeError("Compact comparison uses identical sealed geometry and films; original actor controls unavailable")


def capture_class(*, resident=False, pool_module=None, resident_mixin=None):
    """Resolve Blender-dependent maintained methods only after caller START."""
    need(type(resident) is bool, "Explicit ordinary/resident policy required")
    if pool_module is None:
        import hybrid_batch as pool_module
    bases = (_CompactPool, pool_module._Pool, _SnapshotBridge)
    if resident:
        if resident_mixin is None:
            from resident_pool import ResidentCaptureMixin as resident_mixin
        bases = (_CompactPool, resident_mixin, pool_module._Pool, _SnapshotBridge)
    return type("ResidentCataloguePool" if resident else "OrdinaryCataloguePool", bases,
        {"_pool_module": pool_module})
