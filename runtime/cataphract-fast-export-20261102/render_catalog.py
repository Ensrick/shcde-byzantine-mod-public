"""Explicit per-pose render pieces; no Blender import or source dictionary edits.

The default catalog is a lazy view over the original snapshot and case bindings.
It creates no native IDs and prepares materials only for a requested pool group.
Pool ownership, parking, rendering, field reading and encoding stay in _Pool.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class RenderPiece:
    key: str
    prototype: object
    facing_anchor: str
    materials: tuple
    camera_visible: bool
    coordinate_source: str | None
    logical_assignments: tuple


class SourceRenderCatalog:
    """Original source recipe; snapshot/facing/native ownership remain caller-owned."""
    requires_pbr2x = False

    def __init__(self, capture):
        self.capture = capture
        self.phase = None
        self.closed = False

    def prepare_pose(self):
        if self.closed or self.capture.phase is None or self.phase is not None:
            raise RuntimeError("Render catalog requires one current prepared pose")
        self.phase = self.capture.phase

    def _current(self):
        if self.closed or self.phase is None or self.capture.phase != self.phase:
            raise RuntimeError("Render catalog cannot cross a snapshot boundary")

    def pieces(self, case_key, entry):
        self._current()
        cap = self.capture
        case = cap.base_cases[case_key]
        return tuple(self.source_piece(name, case, entry) for name in sorted(case["objects"]))

    def source_piece(self, name, case, entry):
        cap = self.capture
        slots = case["slots"][name]
        colors = tuple(cap.tile_material(entry, material)[0] if material else None for material in slots)
        assignments = ((name, tuple(material.as_pointer() if material else 0 for material in slots)),)
        return RenderPiece(name, cap.clones[name], name, colors,
            case["groups"][name] == case["role"], name, assignments)

    def prepare_mesh(self, piece, mesh, case):
        self._current()
        if piece.coordinate_source is None:
            raise RuntimeError("Default source piece requires its original coordinate recipe")
        self.capture._coordinate_attributes(piece.coordinate_source, mesh, case)

    def reset_transform(self, obj, piece):
        self.capture._reset_transform(obj, piece.facing_anchor)

    def borrowed_ids(self):
        return dict(objects=set(), meshes=set())

    def release_pose(self):
        self.phase = None
        return dict(complete=True, remaining_owned_ids=0)

    def close(self):
        self.release_pose()
        self.closed = True
        return dict(complete=True, remaining_owned_ids=0)

    def report(self):
        return dict(mode="source", owned_ids=0, prepared_phase=self.phase,
            pool_integrated=True, quality_equivalence_verified=False)
