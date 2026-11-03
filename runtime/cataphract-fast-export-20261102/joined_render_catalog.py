"""Opt-in joined hidden pieces for the existing bounded PBR2x pool.

The default SourceRenderCatalog remains unchanged. This catalog owns a per-pose
OccluderJoin, borrows its verified prototypes, and still lets the pool own every
render mesh/object copy. No protected source/case/clone dictionary is replaced.
"""
from collections import Counter
import math
import time

from render_catalog import RenderPiece, SourceRenderCatalog

RAY_FIELDS = ("visible_diffuse", "visible_glossy", "visible_transmission",
    "visible_volume_scatter", "visible_shadow", "is_holdout", "is_shadow_catcher", "color", "lightgroup")
PREFIX = "@occluder:"


def pointer(value):
    return value.as_pointer() if value is not None else 0


def material_ids(values):
    return tuple(pointer(value) for value in values)


def matrix_values(matrix):
    rows = tuple(tuple(float(value) for value in row) for row in matrix)
    if len(rows) != 4 or any(len(row) != 4 for row in rows) or not all(math.isfinite(v) for row in rows for v in row):
        raise RuntimeError("Finite exact4x4 render-piece frame required")
    return rows


def matrix_delta(left, right):
    return max(abs(a-b) for row_a,row_b in zip(left,right) for a,b in zip(row_a,row_b))


def capture_layout(cap):
    """Dictionary/assignment identities only; source geometry guards remain separate."""
    result = []
    for field in ("sources", "clones"):
        values = getattr(cap, field)
        result.append((field, id(values), tuple(sorted((name, pointer(obj), pointer(obj.data)) for name,obj in values.items()))))
    for field in ("cases", "base_cases"):
        values = getattr(cap, field)
        rows = []
        for key,case in sorted(values.items()):
            rows.append((key, id(case), case["role"], tuple(sorted(case["objects"])),
                tuple(sorted(case["groups"].items())),
                tuple(sorted((name, material_ids(slots)) for name,slots in case["slots"].items()))))
        result.append((field, id(values), tuple(rows)))
    return tuple(result)


class ObjectRenderState:
    """Qualified public instance state for an exclusively pool-owned copy."""
    def __init__(self, obj):
        linking = getattr(obj, "light_linking", None)
        if any(getattr(linking, name, None) is not None for name in ("receiver_collection", "blocker_collection")):
            raise RuntimeError("Joined catalog refuses source object light-link overrides")
        self.fields = {}
        for name in RAY_FIELDS:
            if hasattr(obj, name):
                value = getattr(obj, name)
                self.fields[name] = tuple(value) if name == "color" else value
        cycles = getattr(obj, "cycles", None)
        self.cycles = {}
        props = tuple(cycles.bl_rna.properties) if cycles is not None else ()
        if len(props) > 128:
            raise RuntimeError("Bounded Cycles object state exceeded")
        for prop in props:
            if prop.identifier == "rna_type" or prop.is_readonly:
                continue
            if prop.type not in ("BOOLEAN", "INT", "FLOAT", "ENUM", "STRING"):
                raise RuntimeError("Unqualified writable Cycles object reference")
            value = getattr(cycles, prop.identifier)
            self.cycles[prop.identifier] = tuple(value) if prop.type in ("BOOLEAN", "INT", "FLOAT") and prop.is_array else value

    @staticmethod
    def _apply(owner, values):
        for name,value in values.items():
            current = getattr(owner, name)
            if isinstance(value, tuple): current = tuple(current)
            if current != value: setattr(owner, name, value)

    def apply(self, obj):
        self._apply(obj, self.fields)
        if self.cycles: self._apply(obj.cycles, self.cycles)


class JoinedRenderCatalog(SourceRenderCatalog):
    requires_pbr2x = True

    def __init__(self, capture, *, owner_factory=None, bpy=None, diagnostic=None):
        super().__init__(capture)
        self.owner_factory, self.bpy, self.diagnostic = owner_factory, bpy, diagnostic
        self.owner = None
        self.records, self.case_ids, self.states = {}, {}, {}
        self.build_receipt = None
        self.build_seconds = 0.
        self.frame_validation = {}
        self.borrowed = dict(objects=set(), meshes=set())
        self.requested_entries = set()
        self.external_materials = {pointer(pair[0]):pair[0] for pair in capture.tile_mats.values() if pair[0] is not None}
        if len(self.external_materials) > 4096:
            raise RuntimeError("Bounded primary tile-material registry exceeded")

    def source_piece(self, name, case, entry):
        piece = super().source_piece(name, case, entry)
        # Exact IDs returned by the lazy primary tile-material creation path,
        # never an allowance inferred from arbitrary new Blender Main entries.
        for material in piece.materials:
            if material is not None: self.external_materials[pointer(material)] = material
        return piece

    def prepare_pose(self):
        super().prepare_pose()
        self.frame_validation = dict(validated_descriptors=0, largest_prototype_anchor_delta=0.,
            largest_difference=None, refused=None)
        cap = self.capture
        before = capture_layout(cap)
        if self.owner_factory is None:
            import bpy
            from occluder_join import OccluderJoin
            factory = lambda: OccluderJoin(cap, render_keys=cap.render_keys,
                bpy=self.bpy or bpy, allow_hue=True, diagnostic=self.diagnostic,
                preserved_ids=self._preserved_ids())
        else:
            factory = lambda: self.owner_factory(cap, preserved_ids=self._preserved_ids())
        began = time.monotonic()
        try:
            self.owner = factory()  # Retain ownership before every fallible build/check.
            receipt = self.owner.build()
            if (receipt.get("complete") is not True or receipt.get("native_geometry_verified") is not True
                    or receipt.get("geometry_not_duplicated") is not True or receipt.get("render_calls") != 0
                    or receipt.get("source_frame") != self.phase):
                raise RuntimeError("Verified unchanged-pose occluder construction required")
            self._validate_records()
            if capture_layout(cap) != before:
                raise RuntimeError("Joined catalog changed protected capture dictionaries/assignments")
            # Native join needs live inputs. Its verified prototypes are hidden
            # before the shared pool's isolation check or any actual render.
            for record in self.records.values(): record.prototype.hide_render = True
            self.build_receipt = receipt
        finally:
            self.build_seconds = time.monotonic()-began

    def _validate_records(self):
        cap = self.capture
        records, cases = self.owner.render_descriptors, self.owner.case_descriptors
        if set(cases) != set(cap.render_keys) or not 1 <= len(records) <= 1280:
            raise RuntimeError("Complete bounded render-descriptor catalog required")
        protected = {pointer(obj) for obj in (*cap.sources.values(), *cap.clones.values())}
        protected_meshes = {pointer(obj.data) for obj in (*cap.sources.values(), *cap.clones.values())}
        objects, meshes = set(), set()
        for key,record in records.items():
            obj = record.prototype
            if (record.key != key or not isinstance(key, str) or not key or len(key) > 128
                    or record.already_baked_coords_and_materials is not True
                    or record.facing_anchor not in cap.clones or not record.logical_assignments
                    or any(name not in cap.clones for name,_ in record.logical_assignments)
                    or pointer(obj) in protected or pointer(obj.data) in protected_meshes
                    or pointer(obj) in objects or obj.type != "MESH" or obj.parent is not None
                    or len(obj.constraints) or len(obj.modifiers)):
                raise RuntimeError("Unqualified borrowed joined render descriptor")
            # Native join restores only its owned prototype through another RNA
            # decomposition. That unused world matrix need not match untouched
            # snapshots bit-for-bit. The pool copies LOCAL mesh data, resets
            # original anchor TRS, then assigns the ORIGINAL facing readback.
            # Every consumed original must therefore share both original frames
            # exactly; no matrix tolerance or replacement capture table applies.
            anchor = record.facing_anchor
            prototype = matrix_values(obj.matrix_world)
            current = matrix_values(cap.clones[anchor].matrix_world)
            snapshot = matrix_values(cap.matrices[anchor])
            evidence = dict(descriptor=key, prototype_name=obj.name, prototype_pointer=pointer(obj),
                anchor=anchor, prototype_matrix=prototype, anchor_current_matrix=current,
                anchor_snapshot_matrix=snapshot, anchor_source_current_matrix=matrix_values(cap.sources[anchor].matrix_world),
                prototype_anchor_max_abs_delta=matrix_delta(prototype,current),
                prototype_snapshot_max_abs_delta=matrix_delta(prototype,snapshot),
                anchor_current_snapshot_max_abs_delta=matrix_delta(current,snapshot))
            if evidence["prototype_anchor_max_abs_delta"] > self.frame_validation["largest_prototype_anchor_delta"]:
                self.frame_validation["largest_prototype_anchor_delta"] = evidence["prototype_anchor_max_abs_delta"]
                self.frame_validation["largest_difference"] = evidence
            for name,_ in record.logical_assignments:
                member_current = matrix_values(cap.clones[name].matrix_world)
                member_snapshot = matrix_values(cap.matrices[name])
                if member_current != current or member_snapshot != snapshot:
                    self.frame_validation["refused"] = dict(evidence, member=name,
                        member_current_matrix=member_current, member_snapshot_matrix=member_snapshot,
                        member_source_current_matrix=matrix_values(cap.sources[name].matrix_world),
                        member_anchor_current_max_abs_delta=matrix_delta(member_current,current),
                        member_anchor_snapshot_max_abs_delta=matrix_delta(member_snapshot,snapshot))
                    raise RuntimeError("Joined original member differs from its original facing anchor: "+key+"/"+name)
            self.frame_validation["validated_descriptors"] += 1
            objects.add(pointer(obj)); meshes.add(pointer(obj.data))
            self.states[pointer(obj)] = ObjectRenderState(obj)
        referenced = set()
        for key,case_ids in cases.items():
            case = cap.base_cases[key]
            expected = Counter((name, material_ids(case["slots"][name])) for name in case["objects"]
                               if case["groups"][name] != case["role"])
            if len(case_ids) != len(set(case_ids)) or any(value not in records for value in case_ids):
                raise RuntimeError("Duplicate/missing case descriptor")
            actual = Counter(assignment for value in case_ids for assignment in records[value].logical_assignments)
            if actual != expected:
                raise RuntimeError("Joined case does not cover every hidden source/material exactly once")
            if any(PREFIX+value in case["objects"] for value in case_ids):
                raise RuntimeError("Reserved joined piece key collides with original source")
            referenced.update(case_ids)
        if referenced != set(records):
            raise RuntimeError("Unreferenced joined prototype would retain unnecessary geometry")
        self.records, self.case_ids = dict(records), {key:tuple(values) for key,values in cases.items()}
        self.borrowed = dict(objects=objects, meshes=meshes)

    def pieces(self, case_key, entry):
        self._current()
        if self.build_receipt is None:
            raise RuntimeError("Joined pose did not finish construction")
        cap, case = self.capture, self.capture.base_cases[case_key]
        pieces = [self.source_piece(name, case, entry) for name in sorted(case["objects"])
                  if case["groups"][name] == case["role"]]
        for key in self.case_ids[case_key]:
            record = self.records[key]
            pieces.append(RenderPiece(PREFIX+key, record.prototype, record.facing_anchor,
                tuple(record.prototype.data.materials), False, None, record.logical_assignments))
        for piece in pieces:
            key = pointer(piece.prototype)
            if key not in self.states: self.states[key] = ObjectRenderState(piece.prototype)
        self.requested_entries.add(entry)
        if len(self.requested_entries) > 592:
            raise RuntimeError("Finite joined pose view budget exceeded")
        return tuple(pieces)

    def prepare_mesh(self, piece, mesh, case):
        self._current()
        if piece.coordinate_source is not None:
            return super().prepare_mesh(piece, mesh, case)
        # Complete Mesh.copy preserves the already baked per-member attributes
        # and material indices. Never invoke tile_material or rebake the union.
        if material_ids(mesh.materials) != material_ids(piece.materials):
            raise RuntimeError("Joined pool copy changed prepared material bindings")
        source = piece.prototype.data
        before = tuple((attr.name, attr.domain, attr.data_type) for attr in source.attributes)
        after = tuple((attr.name, attr.domain, attr.data_type) for attr in mesh.attributes)
        if before != after:
            raise RuntimeError("Joined pool copy changed baked attribute schema")

    def reset_transform(self, obj, piece):
        super().reset_transform(obj, piece)
        self.states[pointer(piece.prototype)].apply(obj)

    def borrowed_ids(self):
        return {key:set(values) for key,values in self.borrowed.items()}

    def release_pose(self):
        owner_cleanup = None
        if self.owner is not None:
            owner_cleanup = self.owner.close(preserved_ids=self._preserved_ids())
            if owner_cleanup.get("complete") is not True or owner_cleanup.get("remaining_owned_ids") != 0:
                raise RuntimeError("Joined catalog owner cleanup incomplete")
            self.owner = None
        self.records.clear(); self.case_ids.clear(); self.states.clear()
        self.borrowed = dict(objects=set(), meshes=set())
        self.build_receipt = None; self.requested_entries.clear()
        result = super().release_pose()
        if owner_cleanup is not None: result["owner_cleanup"] = owner_cleanup
        return result

    def _preserved_ids(self):
        preserved = {kind:tuple(values.values()) for kind,values in self.capture._owned.items()}
        preserved["materials"] = tuple(self.external_materials.values())
        return preserved

    def close(self):
        result = self.release_pose()
        self.closed = True
        self.external_materials.clear()
        return result

    def report(self):
        slot_pieces = [piece for slot in self.capture._slots for piece in slot.get("pieces", {}).values()]
        integrated = any(piece.coordinate_source is None for piece in slot_pieces)
        return dict(mode="joined-hidden", prepared_phase=self.phase, build_seconds=self.build_seconds,
            descriptor_count=len(self.records), requested_views=len(self.requested_entries),
            pool_integrated=integrated, borrowed_objects=len(self.borrowed["objects"]),
            borrowed_meshes=len(self.borrowed["meshes"]), frame_validation=self.frame_validation,
            quality_equivalence_verified=False)
