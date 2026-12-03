"""Bounded persistent native tile pool; PBR2x default, hybrid1x experimental.

Import only after the supervising START gate. Original source constructors and
staged native snapshots remain authoritative. No eager per-case/facing tiles
are created; reusable light/object slots and a bounded one-pose mesh cache own
only derived data. Actual rendering/memory/fidelity require the native pilot.
"""
from collections import OrderedDict
from contextlib import contextmanager
import json
import math
from pathlib import Path
import time
from types import MappingProxyType

import bpy
import numpy as np
from mathutils import Matrix

from assembly_probe import full_capture_class
from buffers import NativeFieldReader
from hybrid_probe import (DerivedEmissionScope, aov_signature, shader_signature,
                          white_geometry_material)
from native_scale_probe import PixelScale
from mesh_ownership_probe import ownership
from render_catalog import SourceRenderCatalog
from selective import SelectiveCapture, staged
from native_mask import copy_mask  # Selective import establishes the frozen module path.
from view_batch import (FaceBatchCapture, context_clip_end, plan_batches,
                        set_changed_scalar, tile_translation)

HERE = Path(__file__).resolve().parent
FROZEN = HERE.parents[1]/"art/cataphract/production/full_variants_20261028"
DEFAULT_CASES = tuple("core_"+armor+"_"+finish+black
    for armor in ("lamellar", "scale") for finish in ("steel", "fire_gilded")
    for black in ("", "_black")) + ("horse_Bay", "horse_White")
TRANSFORMS = ("rotation_mode", "location", "rotation_euler", "rotation_quaternion",
              "rotation_axis_angle", "scale", "delta_location", "delta_rotation_euler",
              "delta_rotation_quaternion", "delta_scale")
TILED = staged.efficient.speed_capture.cache.frozen.TiledCapture


def inventory_cases():
    recipe = json.loads((FROZEN/"inputs.json").read_text(encoding="utf-8"))
    receipt = json.loads((FROZEN.parents[1]/"review/variant_fit_finish_r114/shield_exception_receipt_C.json")
                         .read_text(encoding="utf-8"))
    yellow = {row["key"] for row in receipt["rows"] if row["color"] == "Yellow"}
    keys = list(DEFAULT_CASES[:8]) + ["horse_"+row["key"] for row in recipe["coats"]]
    for row in recipe["shields"]:
        keys += ["shield_"+str(row["index"]).zfill(2)+suffix
                 for suffix in ("", "_black", "_yellow") if suffix != "_yellow" or row["key"] in yellow]
    if len(keys) != 74 or len(set(keys)) != 74:
        raise RuntimeError("Frozen full native render inventory must contain exactly74 contexts")
    return tuple(keys)


def nearest_crop(color, geometry):
    """Nearest original1x straight RGB, aligned by real native crop origins."""
    low, high = color["rgba"], geometry["rgba"]
    lx, ly = color["origin"]
    hx, hy = geometry["origin"]
    h, w = high.shape[:2]
    xx, yy = (np.arange(w)+hx)//2-lx, (np.arange(h)+hy)//2-ly
    valid_x, valid_y = (xx >= 0) & (xx < low.shape[1]), (yy >= 0) & (yy < low.shape[0])
    straight = np.divide(low[:, :, :3], low[:, :, 3:4], out=np.zeros_like(low[:, :, :3]),
                         where=low[:, :, 3:4] > 0)
    sampled = np.zeros((h, w, 3), np.float32)
    sampled[np.ix_(valid_y, valid_x)] = straight[yy[valid_y, None], xx[None, valid_x]]
    rgba = high.copy()
    rgba[:, :, :3] = sampled*rgba[:, :, 3:4]
    return rgba


class _Pool:
    full_source = False
    _facing_matrices = FaceBatchCapture._facing_matrices
    tile_material = TILED.tile_material
    restore_single = TILED.restore_single

    def __init__(self, item, scratch, *, selected=None, prepared=None, encoder=None,
                 max_contexts=8, max_pixels=1024*1024, tile_width=1024,
                 stage=None, verify_reuse=False, catalog_factory=None, plan_policy=None):
        if (type(max_contexts) is not int or not 1 <= max_contexts <= 32
                or type(max_pixels) is not int or not 1 <= max_pixels <= (1024*1024 if plan_policy is None else 2*1024*1024)
                or type(tile_width) is not int or not 64 <= tile_width <= 2048
                or not callable(encoder) or type(verify_reuse) is not bool
                or (catalog_factory is not None and not callable(catalog_factory))):
            raise ValueError("Explicit encoder,1..32 contexts and bounded default1Mi/original2Mi film pixels required")
        if plan_policy is not None:
            from original_facing_group import OriginalFacingGroupPlanner
            if (plan_policy is not OriginalFacingGroupPlanner or self.full_source is not True
                    or max_contexts != 30 or max_pixels != 2*1024*1024
                    or catalog_factory is not None and catalog_factory is not SourceRenderCatalog):
                raise ValueError("Original plan policy requires full source,30 contexts and2Mi pixels")
        self.plan_policy = plan_policy
        self.max_contexts, self.max_pixels, self.tile_width = max_contexts, max_pixels, tile_width
        self.encode, self.stage, self.verify_reuse = encoder, stage or (lambda *a, **k: None), verify_reuse
        if self.full_source:
            if selected is not None or prepared is None:
                raise ValueError("Full native inventory requires prepared inputs and no subset")
            super().__init__(item, scratch, prepared=prepared)
            self.render_keys = inventory_cases()
        else:
            chosen = tuple(selected or DEFAULT_CASES)
            if len(set(chosen)) != len(chosen) or any(key not in DEFAULT_CASES for key in chosen):
                raise ValueError("Explicit initial native contexts required")
            super().__init__(item, scratch, selected=chosen, prepared=prepared)
            self.render_keys = chosen
        self.base_cases = {key: self.cases[key] for key in self.render_keys}
        self.entry_views = {key+"__face_"+str(face): (key, face) for key in self.render_keys for face in range(8)}
        self.source_lights = [bpy.data.objects[name] for name in ("Sprite_Key", "Sprite_Fill")]
        self.source_light_matrices = [light.matrix_world.copy() for light in self.source_lights]
        self.original_clip_end = self.cam.cam.data.clip_end
        self.coordinate_by_copy = {ob.as_pointer(): key for key, (_, ob) in self.coordinates.items()}
        self.tiles, self.tile_geometry, self.tile_lights, self.tile_mats = {}, OrderedDict(), {}, {}
        self._slots, self._mask_materials, self._shader_before = [], {}, {}
        self._native_face_matrices, self._prototypes = {}, {}
        self._render_calls, self._reuse_checks, self._reuse_seconds = 0, 0, 0.
        self._owned = {kind: {} for kind in ("objects", "meshes", "lights", "collections")}
        self._protected = {kind: {item.as_pointer() for item in getattr(bpy.data, kind)}
                           for kind in self._owned}
        self._parking, self._closed = None, False
        self._cleanup_number, self._cleanup_records = 0, []
        self._max_objects = max(len(case["objects"]) for case in self.base_cases.values())
        self._mesh_limit = self.max_contexts*self._max_objects
        self.reader = NativeFieldReader(lambda: bpy.data.images, max_pixels=self.max_pixels)
        self.render_backend = None
        self.render_catalog = (catalog_factory or SourceRenderCatalog)(self)

    def stats(self):
        return dict(resident_slots=len(self._slots), resident_objects=sum(len(s["objects"]) for s in self._slots),
            owned_meshes=len(self.tile_geometry), mesh_entry_limit=self._mesh_limit,
            maximum_contexts=self.max_contexts, maximum_film_pixels=self.max_pixels,
            actual_render_calls=self._render_calls, fresh_reuse_checks=self._reuse_checks,
            fresh_reuse_check_seconds=self._reuse_seconds, reuse_matrix_qualified=False,
            full_inventory=self.full_source, source_objects=len(self.sources), metadata_views=len(self.entry_views))

    def diagnostics(self):
        inherited = getattr(super(), "diagnostics", None)
        result = inherited() if inherited else {}
        result.update(self.stats() if hasattr(self, "_slots") else {})
        return result

    def assert_render_isolation(self):
        allowed = {ob.as_pointer() for ob in self.clones.values()}
        allowed.update(ob.as_pointer() for slot in self._slots for ob in slot["objects"])
        unexpected = [ob.name for ob in self.s.objects if ob.type in ("MESH", "CURVE")
                      and not ob.hide_render and ob.as_pointer() not in allowed]
        if unexpected:
            raise RuntimeError("Unexpected source geometry visible: " + ", ".join(unexpected))

    def _own(self, kind, item):
        pointer = item.as_pointer()
        protected = self._protected[kind]
        if kind == "objects":
            protected = protected | {ob.as_pointer() for ob in (*self.sources.values(), *self.clones.values())}
        if kind in ("objects", "meshes"):
            protected = protected | self.render_catalog.borrowed_ids()[kind]
        if pointer in protected or pointer in self._owned[kind]:
            raise RuntimeError("Pool allocation is not a new owned ID")
        self._owned[kind][pointer] = item
        return item

    def _protected_geometry(self):
        return ({ob.data.as_pointer() for ob in (*self.sources.values(), *self.clones.values()) if ob.data}
                | self.render_catalog.borrowed_ids()["meshes"])

    def _mesh_owners(self, meshes, *, protected_geometry=None):
        if not meshes:
            return []
        slots = {ob.as_pointer(): dict(slot=index, ordinal=ordinal)
                 for index, slot in enumerate(self._slots) for ordinal, ob in enumerate(slot["objects"])}
        return ownership(meshes, bpy.data.objects, slots,
            protected_objects={ob.as_pointer() for ob in (*self.sources.values(), *self.clones.values())},
            protected_meshes=self._protected_geometry() if protected_geometry is None else protected_geometry)

    def _preflight_parking(self):
        if self._parking is not None:
            pointer = self._parking.as_pointer()
            rows = self._mesh_owners([self._parking])
            if (pointer not in self._owned["meshes"] or pointer in self._protected_geometry()
                    or pointer in self._protected["meshes"] or rows[0]["users_minus_object_owners"] != 0
                    or rows[0]["use_fake_user"]
                    or any(owner["classification"] != "pool_slot" for owner in rows[0]["owners"])):
                raise RuntimeError("Owned parking mesh has foreign users; refuse cleanup")

    def _preflight_meshes(self, meshes, *, allow_slots):
        pointers = [mesh.as_pointer() for mesh in meshes]
        protected = self._protected_geometry()
        if (len(set(pointers)) != len(pointers) or any(pointer not in self._owned["meshes"]
                or pointer in protected or pointer in self._protected["meshes"]
                or (self._parking is not None and pointer == self._parking.as_pointer())
                for pointer in pointers)):
            raise RuntimeError("Refuse removal of unowned/protected pooled geometry")
        report = self._mesh_owners(meshes, protected_geometry=protected)
        if any(row["users_minus_object_owners"] != 0 or row["use_fake_user"]
                or any(owner["classification"] != "pool_slot" for owner in row["owners"])
                or (not allow_slots and row["users"] != 0) for row in report):
            raise RuntimeError("Owned pooled mesh still has external users; inspect ownership receipt")
        return report

    def _park(self, ob):
        if ob.as_pointer() not in self._owned["objects"] or ob.type != "MESH":
            raise RuntimeError("Refuse parking an unowned pool object")
        if self._parking is None:
            self._parking = self._own("meshes", bpy.data.meshes.new("CAT_Bounded_Empty"))
        if (self._parking.as_pointer() not in self._owned["meshes"]
                or self._parking.as_pointer() in self._protected_geometry()
                or any(self._parking == value[0] for value in self.tile_geometry.values())):
            raise RuntimeError("Invalid owned parking mesh")
        original_data, original_hidden = ob.data, ob.hide_render

        @contextmanager
        def object_storage(index, restore_link):
            slot, primary = ob.material_slots[index], None
            try:
                if slot.link != "OBJECT": slot.link = "OBJECT"
                if slot.link != "OBJECT": raise RuntimeError("Owned object material storage was not exposed")
                yield slot
            except BaseException as error:
                primary = error
                raise
            finally:
                try:
                    if slot.link != restore_link: slot.link = restore_link
                    if slot.link != restore_link: raise RuntimeError("Owned material-slot link was not restored")
                except BaseException as error:
                    if primary is not None:
                        raise BaseExceptionGroup("Object material operation and link restoration failed", [primary, error])
                    raise

        # DATA getters hide Object.mat, and assigning an empty Mesh does not
        # release it. Snapshot only this owned object's override storage first.
        saved = {}
        links = tuple(slot.link for slot in ob.material_slots)
        materials = tuple(m.as_pointer() if m else 0 for m in original_data.materials)
        try:
            for index, link in enumerate(links):
                with object_storage(index, link) as exposed:
                    saved[index] = exposed.material
            ob.hide_render = True
            for index, hidden in saved.items():
                if hidden is not None:
                    with object_storage(index, "DATA") as slot:
                        slot.material = None
                        if slot.material is not None: raise RuntimeError("Owned object material override was not cleared")
                elif ob.material_slots[index].link != "DATA":
                    ob.material_slots[index].link = "DATA"
            if tuple(m.as_pointer() if m else 0 for m in original_data.materials) != materials:
                raise RuntimeError("Parking changed mesh material bindings")
            ob.data = self._parking  # MESH.data=None is ignored by Blender4.4.0 RNA.
            if ob.data != self._parking:
                raise RuntimeError("Native MESH parking assignment did not take effect")
        except BaseException as primary:
            failures = []
            try:
                if ob.data is None or ob.data.as_pointer() != original_data.as_pointer(): ob.data = original_data
                if ob.data is None or ob.data.as_pointer() != original_data.as_pointer():
                    raise RuntimeError("Original pool mesh was not restored during parking rollback")
                for index, link in enumerate(links):
                    try:
                        if index in saved:
                            with object_storage(index, link) as slot:
                                if slot.material != saved[index]: slot.material = saved[index]
                        else:
                            slot = ob.material_slots[index]
                            if slot.link != link: slot.link = link
                            if slot.link != link: raise RuntimeError("Uncaptured owned slot link was not restored")
                    except BaseException as error: failures.append(error)
            except BaseException as error: failures.append(error)
            try: ob.hide_render = original_hidden
            except BaseException as error: failures.append(error)
            if failures: raise BaseExceptionGroup("Pool parking and owned-state rollback failed", [primary, *failures])
            raise

    def _cleanup_receipt(self, report):
        self._cleanup_number += 1
        path = self.scratch/("pool_ownership_"+str(self._cleanup_number % 4)+".json")
        report.update(sequence=self._cleanup_number, previous_phase=getattr(self, "phase", None))
        payload = json.dumps(report, indent=2)
        if len(payload.encode("utf-8")) > 4*1024*1024:
            raise RuntimeError("Pool ownership receipt exceeds4MiB bound")
        path.write_text(payload, encoding="utf-8")
        self._cleanup_records = (self._cleanup_records+[str(path)])[-4:]

    def _release_meshes(self, next_phase=None):
        meshes = [value[0] for value in self.tile_geometry.values()]
        report = dict(next_phase=next_phase, before=self._mesh_owners(meshes), complete=False)
        primary = None
        try:
            self._preflight_parking()
            self._preflight_meshes(meshes, allow_slots=True)
            for slot in self._slots:
                for ob in slot["objects"]:
                    self._park(ob)
                slot["keys"] = {}
                slot.pop("pieces", None)
            report["after_parking"] = self._preflight_meshes(meshes, allow_slots=False)
            if meshes:
                bpy.data.batch_remove(ids=tuple(meshes))
            for row in report["before"]:
                self._owned["meshes"].pop(row["pointer"])
            self.tile_geometry.clear()
            self.tiles.clear()
            report["complete"] = True
        except BaseException as error:
            primary = error
            report["error"] = repr(error)
            raise
        finally:
            if meshes or self._slots:
                try:
                    self._cleanup_receipt(report)
                except BaseException as error:
                    if primary is not None:
                        raise BaseExceptionGroup("Pool cleanup and receipt both failed", [primary, error])
                    raise

    def close(self):
        """Release only explicitly owned pool IDs, after source/image bookends."""
        if getattr(self,"render_backend",None) is not None:
            raise RuntimeError("Close the active render backend before pool deletion")
        if self._closed:
            return dict(complete=True, already_closed=True, remaining_owned_ids=0)
        objects = list(self._owned["objects"].values())
        collections = list(self._owned["collections"].values())
        collection_ids = {item.as_pointer() for item in collections}
        for ob in objects:
            parents = tuple(ob.users_collection)
            allowed = collection_ids | {self.s.collection.as_pointer()}
            if (any(item.as_pointer() not in allowed for item in parents)
                    or ob.users != len(parents)):
                raise RuntimeError("Pool object has foreign owners; refuse close")
        for data in self._owned["lights"].values():
            owners = [ob for ob in bpy.data.objects if ob.data == data]
            if (data.users != len(owners)
                    or any(ob.as_pointer() not in self._owned["objects"] for ob in owners)):
                raise RuntimeError("Pool light data has foreign owners; refuse close")
        for collection in collections:
            parents = list({item.as_pointer(): item for item in [self.s.collection, *bpy.data.collections]
                            if collection.name in item.children}.values())
            refs = [(ob, field) for ob in bpy.data.objects for field in ("receiver_collection", "blocker_collection")
                    if getattr(getattr(ob, "light_linking", None), field, None) == collection]
            if (any(parent != self.s.collection for parent in parents)
                    or any(ob.as_pointer() not in self._owned["objects"] for ob in collection.objects)
                    or any(ob.as_pointer() not in self._owned["objects"] for ob, _ in refs)
                    or collection.users != len(parents)+len(refs)):
                raise RuntimeError("Pool collection has foreign owners; refuse close")
        cache_count = len(self.tile_geometry)
        cache_ids = {value[0].as_pointer() for value in self.tile_geometry.values()}
        self._release_meshes()
        # Pose geometry/material references are detached, while persistent pool
        # IDs still exist for the catalog's explicit client preservation proof.
        catalog_cleanup = self.render_catalog.close()
        if catalog_cleanup.get("complete") is not True or catalog_cleanup.get("remaining_owned_ids") != 0:
            raise RuntimeError("Render catalog did not establish owned cleanup")
        counts = {kind: len(values) for kind, values in self._owned.items()}
        removed_ids = {kind: set(values) for kind, values in self._owned.items()}
        removed_ids["meshes"].update(cache_ids)
        counts["meshes"] += cache_count
        if objects:
            bpy.data.batch_remove(ids=tuple(objects))
        self._owned["objects"].clear()
        self.tiles.clear(); self.tile_lights.clear(); self._slots.clear()
        lights = list(self._owned["lights"].values())
        if any(item.users != 0 for item in lights):
            raise RuntimeError("Owned light data remains in use after object close")
        if lights:
            bpy.data.batch_remove(ids=tuple(lights))
        self._owned["lights"].clear()
        for collection in collections:
            if collection.name in self.s.collection.children:
                self.s.collection.children.unlink(collection)
        if any(item.users != 0 for item in collections):
            raise RuntimeError("Owned collection remains in use after unlink")
        if collections:
            bpy.data.batch_remove(ids=tuple(collections))
        self._owned["collections"].clear()
        if self._parking is not None:
            if self._parking.users != 0:
                raise RuntimeError("Owned parking mesh remains in use after close")
            pointer = self._parking.as_pointer()
            bpy.data.meshes.remove(self._parking)
            self._owned["meshes"].pop(pointer)
            self._parking = None
        if any(self._owned.values()):
            raise RuntimeError("Owned pool IDs remain after close")
        remaining = {kind: sorted(removed_ids[kind] & {item.as_pointer() for item in getattr(bpy.data, kind)})
                     for kind in self._owned}
        if any(remaining.values()):
            raise RuntimeError("Native pool IDs remain registered after close: "+repr(remaining))
        self._closed = True
        return dict(complete=True, already_closed=False, removed=counts, remaining_owned_ids=0,
                    ownership_receipts=self._cleanup_records, render_catalog=catalog_cleanup)

    def _release_snapshots(self):
        """Release only the caller's evaluated snapshots after pose parking."""
        if self.clones:
            meshes = [ob.data for ob in self.clones.values()]
            protected = {ob.data.as_pointer() for ob in self.sources.values() if ob.data}
            if (len({mesh.as_pointer() for mesh in meshes}) != len(meshes)
                    or any(mesh.users != 1 or mesh.as_pointer() in protected for mesh in meshes)):
                raise RuntimeError("Native snapshot meshes must be uniquely owned")
            bpy.data.batch_remove(ids=tuple(self.clones.values()))
            if any(mesh.users != 0 for mesh in meshes):
                raise RuntimeError("Native snapshot mesh remains externally used")
            bpy.data.batch_remove(ids=tuple(meshes))
            self.clones = {}

    def snapshot(self, frame):
        backend=getattr(self,"render_backend",None)
        if backend is not None:
            if getattr(backend,"allows_pose_transition",False) is not True:
                raise RuntimeError("Close the active render backend before snapshot deletion")
            backend.begin_pose(frame)
        if self._closed:
            raise RuntimeError("Closed pool cannot snapshot")
        self._release_meshes(frame)
        self.render_catalog.release_pose()
        self._release_snapshots()
        self._native_face_matrices.clear()
        staged.StagedNativeCapture.snapshot(self, frame)
        self._prototypes = {name: {key: (getattr(ob, key) if key == "rotation_mode" else tuple(getattr(ob, key)))
            for key in TRANSFORMS} for name, ob in self.clones.items()}
        for ob in self.s.objects:
            if ob.type in ("MESH", "CURVE"):
                ob.hide_render = True
        self.restore_single()
        self.render_catalog.prepare_pose()
        if backend is not None:backend.end_pose(frame)

    def _boxes(self, entries):
        boxes, projected, per_source, rotations = {}, {}, {}, {}
        for entry in entries:
            key, face = self.entry_views[entry]
            case = self.base_cases[key]
            # One invocation has one immutable pose and camera. Paint/finish
            # changes do not change these same source points or facing.
            projection_key = (face, tuple(sorted(name for name in case["objects"]
                if case["groups"][name] == case["role"])))
            if projection_key in projected:
                boxes[entry] = projected[projection_key]
                continue
            if face not in rotations:
                rotations[face] = np.array(Matrix.Rotation(math.radians((3-face)*45), 4, "Z"))[:3, :3]
            limits = []
            for name in projection_key[1]:
                source_key = (face, name)
                if source_key not in per_source:
                    points = self.cam.to_px(self.points[name]@rotations[face].T)
                    # A crop is the union of these projected point sets. Keep
                    # only their extrema while this pose/camera is immutable.
                    if len(points):
                        x, y = points[:, 0], points[:, 1]
                        per_source[source_key] = ((x.min(), y.min()), (x.max(), y.max()))
                    else:
                        per_source[source_key] = None
                limit = per_source[source_key]
                if limit is not None:
                    limits.append(limit)
            if not limits:
                raise ValueError("Native crop requires at least one camera-visible point")
            lower = np.minimum.reduce([low for low, _ in limits], axis=0)
            upper = np.maximum.reduce([high for _, high in limits], axis=0)
            left, top = int(np.floor(lower[0]))-6, int(np.floor(lower[1]))-6
            right, bottom = int(np.ceil(upper[0]))+6, int(np.ceil(upper[1]))+6
            if not (left > 1 and top > 1 and right < self.cam.W-1 and bottom < self.cam.H-1):
                raise RuntimeError((entry, "native canvas", left, top, right, bottom))
            boxes[entry] = left, top, right-left, bottom-top
            projected[projection_key] = boxes[entry]
        return boxes

    def _ensure_slots(self, count):
        if self._closed:
            raise RuntimeError("Closed pool cannot allocate slots")
        if not 1 <= count <= self.max_contexts:
            raise ValueError("Resident linked context count exceeds pool bound")
        while len(self._slots) < count:
            index = len(self._slots)
            collection = self._own("collections", bpy.data.collections.new("CAT_Bounded_Context_"+str(index)))
            self.s.collection.children.link(collection)
            lights = []
            for source in self.source_lights:
                light = self._own("objects", source.copy())
                light.data = self._own("lights", source.data.copy())
                self.s.collection.objects.link(light)
                light.light_linking.receiver_collection = collection
                light.light_linking.blocker_collection = collection
                light.hide_render = True
                lights.append(light)
            self._slots.append(dict(collection=collection, lights=lights, objects=[], keys={}))
            self.tile_lights[index] = lights

    def _mesh(self, key, source, colors):
        if key in self.tile_geometry:
            self.tile_geometry.move_to_end(key)
            return self.tile_geometry[key][0]
        if len(self.tile_geometry) >= self._mesh_limit:
            raise RuntimeError("Preflight failed to reserve bounded mesh cache space")
        mesh = source.data.copy()
        protected = self._protected_geometry()
        if mesh.as_pointer() in protected or mesh.users != 0:
            raise RuntimeError("Pooled geometry must own a new unused complete mesh")
        if len(mesh.materials) != len(colors):
            bpy.data.meshes.remove(mesh)
            raise RuntimeError("Native pooled material slot count changed")
        self._own("meshes", mesh)
        self.tile_geometry[key] = (mesh, colors, None)  # Own immediately for error cleanup.
        indices = np.empty(len(mesh.polygons), np.int32)
        mesh.polygons.foreach_get("material_index", indices)
        for i, material in enumerate(colors):
            mesh.materials[i] = material
        actual = np.empty_like(indices)
        mesh.polygons.foreach_get("material_index", actual)
        if not np.array_equal(indices, actual):
            raise RuntimeError("Pooled material binding changed face indices")
        return mesh

    def _coordinate_attributes(self, name, mesh, case):
        needed = set()
        for source in case["slots"][name]:
            if source:
                for node in self.material(source).node_tree.nodes:
                    if node.type == "TEX_COORD" and node.object and node.outputs["Object"].is_linked:
                        needed.add(self.coordinate_by_copy[node.object.as_pointer()])
        for key in needed:
            inverse = np.array(self.coordinate_matrices[key].inverted())
            values = self.points[name]@inverse[:3, :3].T+inverse[:3, 3]
            attr = mesh.attributes.get("CAT_Native_Coord_"+str(key)) or mesh.attributes.new(
                "CAT_Native_Coord_"+str(key), "FLOAT_VECTOR", "POINT")
            attr.data.foreach_set("vector", values.astype(np.float32).ravel())

    def _reset_transform(self, ob, name):
        if ob.parent is not None or len(ob.constraints):
            raise RuntimeError("Pool slot cannot own source parenting or constraints")
        for key, value in self._prototypes[name].items():
            setattr(ob, key, value)

    def _assign(self, ob, piece, target):
        self.render_catalog.reset_transform(ob, piece)
        ob.matrix_world = target
        if self.verify_reuse:
            began = time.monotonic()
            fresh = piece.prototype.copy()
            try:
                self.s.collection.objects.link(fresh)
                fresh.hide_render = True
                self.render_catalog.reset_transform(fresh, piece)
                fresh.matrix_world = target
                if not np.array_equal(np.array(ob.matrix_world), np.array(fresh.matrix_world)):
                    raise RuntimeError(("Reused slot RNA differs from fresh assignment", piece.key))
                self._reuse_checks += 1
            finally:
                bpy.data.objects.remove(fresh, do_unlink=True)
                self._reuse_seconds += time.monotonic()-began

    def _geometry_key(self, piece, colors):
        return (piece.prototype.data.as_pointer(), tuple(m.as_pointer() if m else 0 for m in colors))

    def _set_pool_visibility(self, visible_objects=(), visible_slots=()):
        """Set the complete owned draw set; still hide every other owner on failure."""
        errors = []
        for index, slot in enumerate(self._slots):
            for obj in slot["objects"]:
                try: set_changed_scalar(obj, "hide_render", obj.as_pointer() not in visible_objects)
                except BaseException as error: errors.append(error)
            for light in slot["lights"]:
                try: set_changed_scalar(light, "hide_render", index not in visible_slots)
                except BaseException as error: errors.append(error)
        if errors:
            raise BaseExceptionGroup("Owned pool visibility assignment failed", errors)

    def _stage_pool(self, entries):
        self.stage("before_pool", requested_contexts=len(entries), **self.stats())
        self._ensure_slots(len(entries))
        assignments, needed = [], set()
        for index, entry in enumerate(entries):
            case_key = self.entry_views[entry][0]
            pieces = self.render_catalog.pieces(case_key, entry)
            if len(pieces) > self._max_objects or len({piece.key for piece in pieces}) != len(pieces):
                raise RuntimeError("Render catalog exceeds original piece bound or repeats a key")
            values = []
            for piece in pieces:
                colors = list(piece.materials)
                key = self._geometry_key(piece, colors)
                values.append((piece, key, colors))
                needed.add(key)
            assignments.append(values)
        if len(needed) > self._mesh_limit:
            raise RuntimeError("Current plan exceeds bounded mesh-cache entries")
        excess = len(self.tile_geometry)+len(needed-self.tile_geometry.keys())-self._mesh_limit
        evict = [key for key in self.tile_geometry if key not in needed][:max(0, excess)]
        if len(evict) != max(0, excess):
            raise RuntimeError("No unneeded mesh available for bounded eviction")
        meshes = [self.tile_geometry[key][0] for key in evict]
        self._preflight_meshes([value[0] for value in self.tile_geometry.values()], allow_slots=True)
        self._preflight_parking()
        for index, slot in enumerate(self._slots):
            values = assignments[index] if index < len(assignments) else []
            for ordinal, ob in enumerate(slot["objects"]):
                key = values[ordinal][1] if ordinal < len(values) else None
                if getattr(self, "plan_policy", None) is None:
                    ob.hide_render = True
                if slot["keys"].get(ordinal) != key:
                    self._park(ob)
                    slot["keys"].pop(ordinal, None)
        self._preflight_meshes(meshes, allow_slots=False)
        evicted_pointers = [mesh.as_pointer() for mesh in meshes]
        if meshes:
            bpy.data.batch_remove(ids=tuple(meshes))
        for key, pointer in zip(evict, evicted_pointers):
            self._owned["meshes"].pop(pointer)
            del self.tile_geometry[key]
        self.tiles.clear()
        for index, values in enumerate(assignments):
            slot, entry = self._slots[index], entries[index]
            case, objects = self.base_cases[self.entry_views[entry][0]], {}
            piece_map = {}
            for ordinal, (piece, key, colors) in enumerate(values):
                source = piece.prototype
                if ordinal == len(slot["objects"]):
                    ob = self._own("objects", source.copy())
                    slot["objects"].append(ob)  # Register before fallible scene linking.
                    slot["collection"].objects.link(ob)
                    ob.hide_render = True
                ob = slot["objects"][ordinal]
                created = key not in self.tile_geometry
                mesh = self._mesh(key, source, colors)
                current = ob.data
                if current is None or current.as_pointer() != mesh.as_pointer():
                    ob.data = mesh
                if created:
                    self.render_catalog.prepare_mesh(piece, ob.data, case)
                for material_slot in ob.material_slots:
                    if material_slot.link != "DATA":
                        material_slot.link = "DATA"
                slot["keys"][ordinal] = key
                objects[piece.key] = ob
                piece_map[piece.key] = piece
            slot["pieces"] = piece_map
            self.tiles[index] = objects
        self.stage("after_pool", requested_contexts=len(entries), **self.stats())

    def _white(self, material):
        key = material.as_pointer()
        if key not in self._mask_materials:
            before = shader_signature(material)
            derived, route = copy_mask(material)
            if derived.as_pointer() == key or derived.as_pointer() in {m.as_pointer() for m in self._mask_materials.values()}:
                raise RuntimeError("Geometry helper must return a distinct owned material")
            self._mask_materials[key] = derived  # Own before checking the new copy.
            white_geometry_material(material, derived, "NONE")
            if aov_signature(derived) != aov_signature(material) or shader_signature(material) != before:
                raise RuntimeError("Geometry copy changed protected native AOV/PBR controls")
            self._shader_before[key] = (material, before)
        return self._mask_materials[key]

    def _owned_field(self, name):
        paths = list(self.scratch.glob("current_"+name+"_*.exr"))
        if len(paths) != 1 or paths[0].resolve().parent != self.scratch.resolve():
            raise RuntimeError("Exactly one owned scratch field required: "+name)
        return paths[0]

    def _render_arm(self, plan, boxes, arm, active, *, field_observer=None,
                    diagnostic_offsets=None, diagnostic_clip_end=None, borrow_rgba=False):
        if type(borrow_rgba) is not bool or (borrow_rgba and arm != "pbr2x"):
            raise ValueError("Borrowed RGBA crops require the raw PBR2x stream")
        if diagnostic_offsets is not None or diagnostic_clip_end is not None:
            entries = tuple(entry for entry, _, _ in plan.placements)
            if (arm != "pbr2x" or self.max_contexts != 8 or len(entries) != 8 or len(set(entries)) != 8
                    or type(diagnostic_offsets) is not dict or set(diagnostic_offsets) != set(entries)
                    or any(type(v) not in (int, float) or not 0 <= v <= 3100
                           or not math.isfinite(v) or v % 100 != 0 for v in diagnostic_offsets.values())
                    or type(diagnostic_clip_end) not in (int, float) or not 0 < diagnostic_clip_end <= 3400
                    or not math.isfinite(diagnostic_clip_end)
                    or type(self.original_clip_end) not in (int, float) or not 0 < self.original_clip_end <= 3400
                    or not math.isfinite(self.original_clip_end)
                    or diagnostic_clip_end < max(diagnostic_offsets.values()) + self.original_clip_end):
                raise ValueError("Exact eight-entry bounded diagnostic offsets/far clip required")
            diagnostic_offsets = {entry: float(diagnostic_offsets[entry]) for entry in entries}
        if field_observer is not None and (not callable(field_observer) or arm != "pbr2x"):
            raise ValueError("Raw observer requires explicit PBR2x callback")
        scale = 1 if arm == "color1x" else 2
        backend = getattr(self, "render_backend", None)
        if backend is not None:
            backend.validate(arm)
        if (arm not in ("color1x", "pbr2x", "geometry2x") or plan.pixels > self.max_pixels
                or not 1 <= len(plan.placements) <= self.max_contexts
                or self.cam.W != self.native_cfg["canvas"]["width"]*scale
                or self.cam.H != self.native_cfg["canvas"]["height"]*scale
                or self.s.render.engine != (backend.engine_id if backend is not None else "CYCLES") or self.s.cycles.device != "GPU"
                or self.s.cycles.samples != 64 or self.s.cycles.use_denoising
                or self.s.cycles.use_adaptive_sampling or self.s.render.threads != 2 or self.mask_mode != "native"):
            raise RuntimeError("Actual native fixed64 arm/film/context bounds violated")
        for clone in self.clones.values():
            set_changed_scalar(clone, "hide_render", True)
        for light in self.source_lights:
            set_changed_scalar(light, "hide_render", True)
        for mesh, colors, _ in self.tile_geometry.values():
            for index, color in enumerate(colors):
                value = self._white(color) if arm == "geometry2x" and color else color
                if mesh.materials[index] != value:
                    mesh.materials[index] = value
        stable_visibility = getattr(self, "plan_policy", None) is not None
        if stable_visibility:
            visible_slots = {active[entry] for entry, _, _ in plan.placements}
            visible_objects = {obj.as_pointer() for index in visible_slots for obj in self.tiles[index].values()}
            self._set_pool_visibility(visible_objects, visible_slots)
        else:
            for slot in self._slots:
                for obj in slot["objects"]:
                    set_changed_scalar(obj, "hide_render", True)
                for light in slot["lights"]:
                    set_changed_scalar(light, "hide_render", True)
        width, height = plan.width, plan.height
        r = self.s.render
        for name, value in (("use_border", False), ("use_crop_to_border", False),
                            ("resolution_x", width), ("resolution_y", height)):
            set_changed_scalar(r, name, value)
        self.cam.cam.data.ortho_scale = max(width, height)/self.cam.ppm
        clip = (context_clip_end(len(plan.placements), self.original_clip_end)
                if diagnostic_offsets is None else diagnostic_clip_end)
        self.cam.cam.data.clip_end = clip
        farthest = 100.*(len(plan.placements)-1) if diagnostic_offsets is None else max(diagnostic_offsets.values())
        if float(self.cam.cam.data.clip_end) < farthest+self.original_clip_end:
            raise RuntimeError("Actual far clip excludes a pooled context")
        for offset_index, (entry, px, py) in enumerate(plan.placements):
            slot_index = active[entry]
            key, face = self.entry_views[entry]
            offset = 100.*offset_index if diagnostic_offsets is None else diagnostic_offsets[entry]
            transform = Matrix.Translation(tile_translation(self.cam, boxes[entry], (px, py), (width, height), offset))
            matrices = self._facing_matrices(face)
            for name, obj in self.tiles[slot_index].items():
                piece = self._slots[slot_index]["pieces"][name]
                self._assign(obj, piece, transform@matrices[piece.facing_anchor])
                if not stable_visibility:
                    set_changed_scalar(obj, "hide_render", False)
                set_changed_scalar(obj, "visible_camera", piece.camera_visible)
                set_changed_scalar(obj, "pass_index", int(offset))
                if any(slot.link != "DATA" for slot in obj.material_slots):
                    raise RuntimeError("Pooled objects must retain shared DATA material bindings")
            for light, matrix in zip(self._slots[slot_index]["lights"], self.source_light_matrices):
                if not stable_visibility:
                    set_changed_scalar(light, "hide_render", False)
                light.matrix_world = transform@matrix
        self.out.file_slots[0].path = "current_rgba_"
        for name, slot in zip(("zaid", "team", "weight"), self.fields.file_slots):
            slot.path = "current_"+name+"_"
        set_changed_scalar(self.fields, "mute", arm == "color1x")
        self.assert_render_isolation()
        def context_ids():
            return dict(scene=int(bpy.context.scene.as_pointer()),
                        view_layer=int(bpy.context.view_layer.as_pointer()))
        before_context = context_ids()
        layer = self.s.view_layers[0]
        owned_context = dict(scene=int(self.s.as_pointer()), view_layer=int(layer.as_pointer()))
        with bpy.context.temp_override(scene=self.s, view_layer=layer):
            effective_context = context_ids()
            if effective_context != owned_context:
                raise RuntimeError("Render update did not select the owned Scene/view layer")
            bpy.context.view_layer.update()
        after_context = context_ids()
        if after_context != before_context:
            raise RuntimeError("Render update did not restore the caller context")
        self.stage("pre_render", arm=arm, width=width, height=height, entries=len(plan.placements),
            context_update=dict(before=before_context, effective=effective_context,
                after=after_context, owned=owned_context), **self.stats())
        began = time.monotonic()
        if backend is None:
            bpy.ops.render.render()
        else:
            fields, _ = backend.render(arm, (width, height))
        seconds = time.monotonic()-began
        self._render_calls += 1
        self.stage("post_render", arm=arm, width=width, height=height, render_seconds=seconds, **self.stats())
        reading = time.monotonic()
        if backend is not None:
            pass  # Already copied by the owned engine callback, before job teardown.
        elif arm == "color1x":
            fields = self.reader.read_rgba(self._owned_field("rgba"), (width, height))
        else:
            fields = self.reader.read_native({name: self._owned_field(name)
                for name in ("rgba", "zaid", "weight", "team")}, (width, height))
        self.stage("after_field_read", arm=arm, width=width, height=height, **self.stats())
        if field_observer is not None:
            borrowed = type(fields)(*(value.view() for value in fields))
            for value in borrowed:
                value.flags.writeable = False
            field_observer(borrowed)
            del borrowed, value
        result = {}
        for entry, px, py in plan.placements:
            left, top, w, h = boxes[entry]
            crop = (fields if arm == "color1x" else fields.rgba)[py:py+h, px:px+w]
            # Raw streaming borrows through its callback; its bounded encoder
            # queue already takes the required immutable copy before returning.
            # Keep this film alive via the NumPy base until its crops drain.
            # Encoded/diagnostic callers retain their independent crop copies.
            rgba = crop.view() if borrow_rgba else crop.copy()
            if borrow_rgba:
                rgba.flags.writeable = False
            alpha = rgba[:, :, 3]
            if (not np.isfinite(rgba).all() or np.any(alpha[[0, -1], :] > 0)
                    or np.any(alpha[:, [0, -1]] > 0)):
                raise RuntimeError("Actual finite pooled color must fit inside measured crop")
            record = dict(rgba=rgba, origin=(left, top))
            if arm != "color1x":
                weight = fields.weight[py:py+h, px:px+w]
                aid = fields.aid[py:py+h, px:px+w]
                covered = alpha > 0
                positive_weight = weight > 0
                if not np.all(positive_weight[covered]):
                    raise RuntimeError("Native pooled AOV coverage missing")
                depth = np.divide(aid, weight, out=np.full_like(alpha, np.inf), where=positive_weight)
                covered_depth = depth[covered]
                if not (np.isfinite(covered_depth).all() and (covered_depth > 0).all()
                        and (covered_depth < 65.534).all()):
                    raise RuntimeError("Native pooled covered depth missing")
                del covered_depth
                eligible = np.divide(fields.team[py:py+h, px:px+w], weight,
                                     out=np.zeros_like(alpha), where=positive_weight)
                if not np.isfinite(eligible).all() or eligible.min() < -.0001 or eligible.max() > 1.001:
                    raise RuntimeError("Native pooled authored team AOV outside bounds")
                np.clip(eligible, 0, 1, out=eligible)
                np.multiply(eligible, alpha, out=eligible)
                record.update(depth=depth, team=eligible)
            result[entry] = record
        return result, dict(arm=arm, width=width, height=height, entries=len(plan.placements),
                            render_seconds=seconds, read_and_crop_seconds=time.monotonic()-reading,
                            transport="direct" if backend is not None else "exr",
                            render_includes_field_readback=backend is not None)

    def _field_layout(self, saved=None):
        tree = self.s.node_tree
        if saved is None:
            saved = [(socket.name, slot.path, tuple(link.from_socket for link in socket.links))
                     for socket, slot in zip(self.fields.inputs, self.fields.file_slots)]
            chosen = [row for row in saved if row[0] != "z"]
        else:
            chosen = saved
        self.fields.file_slots.clear()
        for name, path, sources in chosen:
            self.fields.file_slots.new(name)
            self.fields.file_slots[-1].path = path
            for source in sources:
                tree.links.new(source, self.fields.inputs[name])
        return saved

    def stream_views(self, consume, *, mode="pbr2x", requested=None, plan_indices=None, field_observer=None, plan_validator=None):
        """Optional plan indices select from the complete original packing; never repack.

        The raw-field observer borrows read-only full-film views for this callback
        only. Explicit diagnostics must copy just their bounded retained crops.
        """
        return self._stream(consume, mode=mode, requested=requested, encoded=True,
                            plan_indices=plan_indices, field_observer=field_observer, plan_validator=plan_validator)

    def stream_fields(self, consume, *, mode="pbr2x", requested=None):
        """Deliver ((case, source_phase, face), rgba, depth, team, origin, metadata).

        Float32 views are read-only and borrowed only until the callback returns.
        A bounded queue must copy them before returning; do not retain the views.
        This path never calls the packet encoder. Pool close remains caller-owned.
        """
        return self._stream(consume, mode=mode, requested=requested, encoded=False)

    def _stream(self, consume, *, mode, requested, encoded, plan_indices=None, field_observer=None, plan_validator=None):
        plan_policy = getattr(self, "plan_policy", None)
        if plan_policy is not None:
            from original_facing_group import OriginalFacingGroupPlanner
            if (plan_policy is not OriginalFacingGroupPlanner or self.full_source is not True
                    or self.max_contexts != 30 or self.max_pixels != 2*1024*1024
                    or type(self.render_catalog) is not SourceRenderCatalog
                    or mode != "pbr2x" or requested is not None or plan_indices is not None):
                raise ValueError("Original plan policy requires the complete source PBR2x stream")
        if (plan_indices is not None and (requested is not None or type(plan_indices) is not tuple
                or not plan_indices or any(type(value) is not int or value < 0 for value in plan_indices)
                or len(set(plan_indices)) != len(plan_indices))):
            raise ValueError("Unique original plan indices cannot be combined with requested-view repacking")
        if plan_validator is not None and (not callable(plan_validator) or mode != "pbr2x"):
            raise ValueError("Original plan validator is restricted to PBR2x")
        if field_observer is not None and (not callable(field_observer) or mode != "pbr2x"):
            raise ValueError("Raw full-film observer is restricted to PBR2x")
        if not callable(consume) or mode not in ("pbr2x", "hybrid1x") or self.phase is None:
            raise ValueError("Snapshot and explicit PBR2x/default or experimental hybrid1x mode required")
        if self.render_catalog.requires_pbr2x and mode != "pbr2x":
            raise ValueError("Derived render catalog is restricted to PBR2x")
        entries = list(self.entry_views) if requested is None else list(requested)
        if (not entries or len(entries) != len(set(entries))
                or any(entry not in self.entry_views for entry in entries)):
            raise ValueError("Unique current metadata views required")
        self.restore_single()
        camera, saved_layout = PixelScale(self), None
        saved_mute, reports, count = self.fields.mute, [], 0
        pool_seconds = encode_seconds = consume_seconds = 0.
        schedule = None
        try:
            camera.set(2)
            high_boxes = self._boxes(entries)
            if plan_policy is None:
                plans = plan_batches(high_boxes, width=self.tile_width, max_pixels=self.max_pixels,
                                     max_entries=self.max_contexts)
            else:
                schedule = plan_policy(self.render_keys, self.entry_views, high_boxes, plan_batches,
                    full_source=self.full_source, mode=mode, max_contexts=self.max_contexts,
                    max_pixels=self.max_pixels)
                plans = schedule.plans
            # No pool clones/material copies precede the actual film/layout proof.
            if any(plan.pixels > self.max_pixels or len(plan.placements) > self.max_contexts for plan in plans):
                raise RuntimeError("Native pool preflight bounds failed")
            chosen = tuple(enumerate(plans))
            if plan_indices is not None:
                if any(index >= len(plans) for index in plan_indices):
                    raise ValueError("Original plan index exceeds complete inventory layout")
                chosen = tuple((index, plans[index]) for index in plan_indices)
            diagnostic_boxes = MappingProxyType(high_boxes) if (plan_validator is not None or field_observer is not None) else None
            if plan_validator is not None:
                for plan_index, plan in chosen:
                    plan_validator(plan_index, plan, diagnostic_boxes)
            saved_layout = self._field_layout()
            for plan_index, plan in chosen:
                group = [entry for entry, _, _ in plan.placements]
                staging = time.monotonic()
                self._stage_pool(group)
                pool_seconds += time.monotonic()-staging
                active = {entry: index for index, entry in enumerate(group)}
                color = None
                if mode == "hybrid1x":
                    self.restore_single()
                    camera.set(1)
                    low_boxes = self._boxes(group)
                    low_plans = plan_batches(low_boxes, width=self.tile_width, max_pixels=self.max_pixels,
                                             max_entries=self.max_contexts)
                    color = {}
                    for low_plan in low_plans:
                        records, report = self._render_arm(low_plan, low_boxes, "color1x", active)
                        color.update(records)
                        records.clear()
                        del records
                        reports.append(report)
                    self.restore_single()
                    camera.set(2)
                observer_options = {} if field_observer is None else dict(field_observer=
                    lambda fields: field_observer(plan_index, plan, diagnostic_boxes, fields))
                if not encoded and mode == "pbr2x":
                    observer_options["borrow_rgba"] = True
                geometry, report = self._render_arm(plan, high_boxes,
                    "geometry2x" if mode == "hybrid1x" else "pbr2x", active, **observer_options)
                reports.append(report)
                for entry in group:
                    source = geometry[entry]
                    rgba = nearest_crop(color[entry], source) if color is not None else source["rgba"]
                    key, face = self.entry_views[entry]
                    if encoded:
                        encoding = time.monotonic()
                        packet, info = self.encode(rgba, source["depth"], source["team"], source["origin"])
                        encode_seconds += time.monotonic()-encoding
                        if info["scale"] != 2:
                            raise RuntimeError("Corrected native encoder must retain actual scale2 fields")
                        info.update(case=key, facing=face, phase=self.phase, origin=list(source["origin"]),
                                    representation=mode, quality_equivalence_verified=False)
                        consuming = time.monotonic()
                        consume(key, face, packet, info, (rgba, source["depth"], source["team"]),
                                dict(color=color[entry] if color is not None else source,
                                     geometry=source, representation=mode))
                        del packet, info
                    else:
                        fields = tuple(value.view() for value in (rgba, source["depth"], source["team"]))
                        if any(value.dtype != np.float32 for value in fields):
                            raise RuntimeError("Raw native fields must retain float32 precision")
                        for value in fields:
                            value.flags.writeable = False
                        metadata = dict(scale=2, case=key, facing=face, phase=self.phase,
                            origin=list(source["origin"]), representation=mode, quality_equivalence_verified=False)
                        consuming = time.monotonic()
                        consume((key, self.phase, face), *fields, tuple(source["origin"]), metadata)
                        del fields, metadata, value
                    consume_seconds += time.monotonic()-consuming
                    count += 1
                    del rgba
                geometry.clear()
                if color is not None:
                    color.clear()
                del source
                # Original films may retain their exact draw set while idle;
                # all rasters are released and final/exception unwind still hides all.
                if plan_policy is None:
                    for slot in self._slots:
                        for obj in slot["objects"]:
                            obj.hide_render = True
                        for light in slot["lights"]:
                            light.hide_render = True
                self.stage("after_pool_release", released_rasters=True, persistent_slots=True, **self.stats())
            result = dict(views=count, mode=mode, batches=reports, pool_stage_seconds=pool_seconds,
                          synchronous_encode_seconds=encode_seconds, sink_callback_seconds=consume_seconds, **self.stats())
            if schedule is not None:
                result["plan_policy"] = schedule.record()
            return result
        finally:
            try:
                if plan_policy is not None:
                    self._set_pool_visibility()  # Includes owners omitted by a partial tiles rebuild.
            finally:
                for mesh, colors, _ in self.tile_geometry.values():
                    for index, material in enumerate(colors):
                        mesh.materials[index] = material
                if saved_layout is not None:
                    self._field_layout(saved_layout)
                self.fields.mute = saved_mute
                self.restore_single()
                camera.restore()

    def direct_reference(self, case, face, scale, *, whole=False, role=None, geometry=False):
        if case not in self.base_cases or not 0 <= face < 8 or scale not in (1, 2):
            raise ValueError("Explicit existing native case/facing/scale required")
        self.restore_single()
        camera = PixelScale(self)
        alias = "CAT_Direct_Control"
        if alias in self.cases:
            raise ValueError("Owned direct control alias already exists")
        self.cases[alias] = dict(self.base_cases[case], role=role or self.base_cases[case]["role"])
        try:
            camera.set(scale)
            if geometry:
                if scale != 2:
                    raise ValueError("Direct geometry control is2x only")
                with self._clone_object_bindings(), DerivedEmissionScope(
                        self, copy_mask, lambda m: bpy.data.materials.remove(m), emission_sampling="NONE"):
                    packet, info, arrays = self.render(alias, face, whole=whole)
            else:
                packet, info, arrays = self.render(alias, face, whole=whole)
            return packet if scale == 2 else None, info, arrays
        finally:
            self.cases.pop(alias)
            self.restore_single()
            camera.restore()

    @contextmanager
    def _clone_object_bindings(self):
        """Prepare all derived clones for the strict mask scope; restore DATA too."""
        saved = [(slot, slot.link, slot.material) for clone in self.clones.values()
                 for slot in clone.material_slots]
        try:
            for slot, _, material in saved:
                slot.link = "OBJECT"
                slot.material = material
            yield
        finally:
            for slot, link, material in saved:
                slot.link = "OBJECT"
                slot.material = material
                slot.link = link

    def verify(self):
        for material, before in self._shader_before.values():
            if shader_signature(material) != before:
                raise RuntimeError("Source tile PBR shader changed across geometry arm")
        return super().verify()


class HybridFaceBatchCapture(_Pool, SelectiveCapture):
    """Initial explicitly selected ten-context source, no eager tile staging."""


class FullHybridFaceBatchCapture(_Pool, full_capture_class(staged, memo_guard_images=True)):
    """Original full constructor,74 render contexts plus shadow metadata."""
    full_source = True


def create_capture(item, scratch, *, full_inventory=False, **kwargs):
    if type(full_inventory) is not bool:
        raise ValueError("Full inventory is a separate explicit opt-in")
    cls = FullHybridFaceBatchCapture if full_inventory else HybridFaceBatchCapture
    return cls(item, scratch, **kwargs)
