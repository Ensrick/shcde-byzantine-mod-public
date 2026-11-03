"""Finite native case/facing tiles in bounded renders, with shared pose meshes.

Rendering math is scoped from frozen full_variants_20261028/tiled_capture.py:
same orthographic crop/translation, PBR material copies, isolated unrotated
lights, object-index depth offset and CLY1 encoder. This changes invocation and
instance layout; pixel/precision/speed equivalence requires a native pilot.
Import after the worker's hard-Job token gate, like SelectiveCapture itself.
"""
from dataclasses import dataclass
import importlib
import math
from operator import index
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix

from buffers import NativeFieldReader
from selective import SelectiveCapture


HERE = Path(__file__).resolve().parent
FROZEN = HERE.parents[1] / "art/cataphract/production/full_variants_20261028"
MAX_PIXELS = 8 * 1024 * 1024
DEFAULT_CONTEXTS = 32
# Blender4.4 has64 IDs in each separate receiver/blocker set namespace;
# zero is the unlinked default. This is not permission to assume all63 are
# available in a live scene. The capacity worker must establish that separately.
MAX_LINKED_CONTEXTS = 63


def _integer(value, label):
    if isinstance(value, (bool, np.bool_)):
        raise ValueError(label + " must be a positive integer")
    try:
        result = index(value)
    except TypeError as exc:
        raise ValueError(label + " must be a positive integer") from exc
    if result <= 0:
        raise ValueError(label + " must be a positive integer")
    return result


def validate_faces(faces):
    result = tuple(faces)
    if not result or len(result) > 8 or len(set(result)) != len(result):
        raise ValueError("Explicit unique native facings required")
    if any(isinstance(v, (bool, np.bool_)) or not isinstance(v, (int, np.integer)) or not 0 <= v < 8
           for v in result):
        raise ValueError("Native facing must be0..7")
    return tuple(int(v) for v in result)


@dataclass(frozen=True)
class BatchPlan:
    width: int
    height: int
    placements: tuple  # (entry, left, top), with original four-pixel gutter.

    @property
    def pixels(self):
        return self.width * self.height


def plan_batches(boxes, *, width=1536, max_pixels=2 * 1024 * 1024, max_entries=DEFAULT_CONTEXTS):
    """Frozen deterministic shelf order, split before a pixel/link-table bound.

    Boxes are original native left/top/width/height. No rescaling/recentering.
    The fixed width and eight-pixel shelf gap match the frozen tile transport.
    """
    width, max_pixels, max_entries = (_integer(width, "width"),
        _integer(max_pixels, "max_pixels"), _integer(max_entries, "max_entries"))
    if width > 8192 or max_pixels > MAX_PIXELS or max_entries > MAX_LINKED_CONTEXTS or not boxes:
        raise ValueError("Finite original tile/link limits required")
    for key, box in boxes.items():
        if len(box) != 4 or any(not isinstance(v, (int, np.integer)) or isinstance(v, (bool, np.bool_)) for v in box):
            raise ValueError("Integer native crop boxes required")
        left, top, w, h = box
        if (left < 2 or top < 2 or not 1 <= w <= 2048 or not 1 <= h <= 2048
                or w + 8 >= width or w * h > 1024 * 1024):
            raise ValueError("Crop exceeds original native packet/tile bounds: " + str(key))
    ordered = sorted(boxes, key=lambda key: (-boxes[key][3], key))
    groups, placements, x, y, row_h = [], [], 0, 0, 0
    for key in ordered:
        w, h = boxes[key][2:]
        nx, ny, nr = x, y, row_h
        if nx + w + 8 > width:
            nx, ny, nr = 0, ny + nr, 0
        height = ny + max(nr, h + 8)
        if placements and (len(placements) >= max_entries or width * height > max_pixels or height >= 8192):
            groups.append(BatchPlan(width, y + row_h, tuple(placements)))
            placements, nx, ny, nr = [], 0, 0, 0
            height = h + 8
        if width * height > max_pixels or height >= 8192:
            raise ValueError("One native crop cannot fit the requested pixel budget")
        placements.append((key, nx + 4, ny + 4))
        x, y, row_h = nx + w + 8, ny, max(nr, h + 8)
    if placements:
        groups.append(BatchPlan(width, y + row_h, tuple(placements)))
    return tuple(groups)


def context_clip_end(entries, original_clip_end):
    """Preserve original transport by default; cover opt-in farther contexts.

    Native camera distance/range is already included in original_clip_end.
    The two-unit margin tolerates the camera property's float32 readback.
    """
    entries = _integer(entries, "entries")
    if entries > MAX_LINKED_CONTEXTS:
        raise ValueError("Context count exceeds the explicit linked-set bound")
    if (type(original_clip_end) not in (int, float) or not math.isfinite(original_clip_end)
            or original_clip_end <= 0):
        raise ValueError("Original camera far clip must be finite and positive")
    return (3400. if entries <= DEFAULT_CONTEXTS else
            max(3400., 100.*(entries-1)+original_clip_end+2.))


def tile_translation(camera, box, position, size, offset):
    """Exactly the frozen camera-plane/depth translation, no rotation of light."""
    left, top = box[:2]
    px, py = position
    width, height = size
    return (camera.right * ((px-left-(width-camera.W)/2)/camera.ppm)
            - camera.up * ((py-top-(height-camera.H)/2)/camera.ppm)
            + camera.d * offset)


def _native_encoder():
    module = importlib.import_module("layer_packet")
    if Path(module.__file__).resolve() != (FROZEN / "layer_packet.py").resolve():
        raise RuntimeError("Only the original native CLY1 encoder is allowed")
    return module.encode


def set_changed_scalar(owner, name, value):
    """Avoid dirtying RNA for already-equal bool/int values only."""
    if type(value) not in (bool, int):
        raise TypeError("Only exact bool/int render properties may skip equal writes")
    current = getattr(owner, name, None)
    if type(current) is not type(value) or current != value:
        setattr(owner, name, value)


class FaceBatchCapture(SelectiveCapture):
    def __init__(self, item, scratch, *, selected, faces=range(8), max_pixels=2*1024*1024,
                 max_output_pixels=MAX_PIXELS, tile_width=1536, prepared=None,
                 max_contexts=DEFAULT_CONTEXTS):
        faces = validate_faces(faces)
        self.max_contexts = max_contexts
        self.max_pixels = _integer(max_pixels, "max_pixels")
        self.max_output_pixels = _integer(max_output_pixels, "max_output_pixels")
        self.tile_width = _integer(tile_width, "tile_width")
        self._native_face_matrices = {}
        if self.max_pixels > MAX_PIXELS or self.max_output_pixels > MAX_PIXELS:
            raise ValueError("Face batches and retained crops have a hard eight-megapixel bound")
        super().__init__(item, scratch, selected=selected, prepared=prepared)
        self.base_cases, self.entry_views, self._advanced = dict(self.cases), {}, set()
        self.cases = {}
        for key, case in self.base_cases.items():
            original = case["advance"]
            def once(frame, *, original=original, key=key):
                if key not in self._advanced:
                    original(frame)
                    self._advanced.add(key)
            for face in faces:
                entry = key + "__face_" + str(face)
                self.cases[entry] = dict(case, key=entry, advance=once if original else None)
                self.entry_views[entry] = (key, face)
        expected = {name for case in self.base_cases.values() for name in case["objects"]}
        if set(self.sources) != expected:
            raise RuntimeError("Expanded views must not change original source geometry")
        self.reader = NativeFieldReader(lambda: bpy.data.images, max_pixels=self.max_pixels)
        self.encode = _native_encoder()
        self._batch_reports, self._render_calls = [], 0

    @property
    def max_contexts(self):
        return self._max_contexts

    @max_contexts.setter
    def max_contexts(self, value):
        value = _integer(value, "max_contexts")
        if value > MAX_LINKED_CONTEXTS:
            raise ValueError("Explicit context capacity must be1..63")
        self._max_contexts = value

    def snapshot(self, frame):
        self._advanced.clear()
        self._native_face_matrices.clear()
        return super().snapshot(frame)

    def _facing_matrices(self, face):
        """Keep the original facing assignment/RNA readback before translation.

        Blender decomposes an assigned matrix. Multiplying T@(R@base) directly
        skips that real native boundary and differs from T@clone.matrix_world.
        Cache copied readbacks only within this immutable source snapshot.
        """
        if face not in self._native_face_matrices:
            if len(self._native_face_matrices) >= 8:
                raise RuntimeError("Native facing matrix cache exceeds eight facings")
            self.facing(face)
            self._native_face_matrices[face] = {
                name: clone.matrix_world.copy() for name, clone in self.clones.items()}
        return self._native_face_matrices[face]

    def _boxes(self, entries):
        boxes = {}
        for entry in entries:
            _, face = self.entry_views[entry]
            case = self.cases[entry]
            rot = np.array(Matrix.Rotation(math.radians((3-face)*45), 4, "Z"))[:3, :3]
            points = np.vstack([self.cam.to_px(self.points[name] @ rot.T)
                for name in case["objects"] if case["groups"][name] == case["role"]])
            left, top = int(np.floor(points[:, 0].min()))-6, int(np.floor(points[:, 1].min()))-6
            right, bottom = int(np.ceil(points[:, 0].max()))+6, int(np.ceil(points[:, 1].max()))+6
            if not (left > 1 and top > 1 and right < self.cam.W-1 and bottom < self.cam.H-1):
                raise RuntimeError((entry, self.phase, "native canvas", left, top, right, bottom))
            boxes[entry] = (left, top, right-left, bottom-top)
        return boxes

    def _owned_field(self, name):
        paths = list(self.scratch.glob("current_" + name + "_*.exr"))
        if len(paths) != 1 or paths[0].resolve().parent != self.scratch.resolve():
            raise RuntimeError("Exactly one owned native scratch field required: " + name)
        return paths[0]

    def _render_group(self, plan, boxes):
        if (self.s.render.engine != "CYCLES" or self.s.cycles.device != "GPU"
                or self.s.cycles.samples != 64 or self.s.render.threads != 2 or self.mask_mode != "native"
                or self.cam.W != self.native_cfg["canvas"]["width"]*2
                or self.cam.H != self.native_cfg["canvas"]["height"]*2):
            raise RuntimeError("Frozen native GPU/64-sample/2x render configuration required")
        for clone in self.clones.values():
            set_changed_scalar(clone, "hide_render", True)
        for light in self.source_lights:
            set_changed_scalar(light, "hide_render", True)
        for mesh, colors, _ in self.tile_geometry.values():
            for i, material in enumerate(colors):
                if mesh.materials[i] != material:
                    mesh.materials[i] = material
        for entry, objects in self.tiles.items():
            for obj in objects.values():
                set_changed_scalar(obj, "hide_render", True)
            for light in self.tile_lights[entry]:
                set_changed_scalar(light, "hide_render", True)
        width, height = plan.width, plan.height
        r = self.s.render
        set_changed_scalar(r, "use_border", False)
        set_changed_scalar(r, "use_crop_to_border", False)
        set_changed_scalar(r, "resolution_x", width)
        set_changed_scalar(r, "resolution_y", height)
        self.cam.cam.data.ortho_scale = max(width, height)/self.cam.ppm
        if not 1 <= len(plan.placements) <= self.max_contexts:
            raise ValueError("Actual film exceeds the requested context capacity")
        requested_clip = context_clip_end(len(plan.placements), self.original_clip_end)
        self.cam.cam.data.clip_end = requested_clip
        actual_clip = float(self.cam.cam.data.clip_end)
        if (not math.isfinite(actual_clip) or actual_clip < 3400.
                or actual_clip < 100.*(len(plan.placements)-1)+self.original_clip_end):
            raise RuntimeError("Actual camera far clip cannot cover translated native actor range")
        for index, (entry, px, py) in enumerate(plan.placements):
            case, face = self.cases[entry], self.entry_views[entry][1]
            offset = 100. * index
            translation = tile_translation(self.cam, boxes[entry], (px, py), (width, height), offset)
            transform = Matrix.Translation(translation)
            matrices = self._facing_matrices(face)
            for name, obj in self.tiles[entry].items():
                set_changed_scalar(obj, "hide_render", False)
                set_changed_scalar(obj, "visible_camera", case["groups"][name] == case["role"])
                # Original rotation passed through clone RNA before this read.
                obj.matrix_world = transform @ matrices[name]
                set_changed_scalar(obj, "pass_index", int(offset))
                if any(slot.link != "DATA" for slot in obj.material_slots):
                    raise RuntimeError("Temporary object material override would duplicate native BVHs")
            for light, matrix in zip(self.tile_lights[entry], self.source_light_matrices):
                set_changed_scalar(light, "hide_render", False)
                light.matrix_world = transform @ matrix
        self.out.file_slots[0].path = "current_rgba_"
        for name, slot in zip(("z", "zaid", "team", "weight"), self.fields.file_slots):
            slot.path = "current_" + name + "_"
        set_changed_scalar(self.fields, "mute", False)
        self.assert_render_isolation()
        bpy.context.view_layer.update()
        bpy.ops.render.render()
        self._render_calls += 1
        fields = self.reader.read_native({name: self._owned_field(name) for name in
            ("rgba", "zaid", "weight", "team")}, (width, height))
        # Raw-Z is unused, but was produced by the original native compositor.
        self._owned_field("z").unlink()
        result = {}
        for entry, px, py in plan.placements:
            left, top, w, h = boxes[entry]
            color = fields.rgba[py:py+h, px:px+w].copy()
            alpha = color[:, :, 3]
            aid, weight = fields.aid[py:py+h, px:px+w], fields.weight[py:py+h, px:px+w]
            covered = alpha > 0
            if not np.all(weight[covered] > 0):
                raise RuntimeError("Native coverage missing on a covered face tile")
            depth = np.divide(aid, weight, out=np.full_like(alpha, np.inf), where=weight > 0)
            if not np.isfinite(depth[covered]).all() or np.any(depth[covered] <= 0) or np.any(depth[covered] >= 65.534):
                raise RuntimeError("Actual native camera depth missing on a covered face tile")
            eligible = np.divide(fields.team[py:py+h, px:px+w], weight,
                                 out=np.zeros_like(alpha), where=weight > 0)
            if not np.isfinite(eligible).all() or eligible.min() < -.0001 or eligible.max() > 1.001:
                raise RuntimeError("Actual native team AOV outside frozen coverage bounds")
            team = np.clip(eligible, 0, 1) * alpha
            if np.any(alpha[[0, -1], :] > 0) or np.any(alpha[:, [0, -1]] > 0):
                raise RuntimeError("Native face tile touches its measured crop")
            packet, info = self.encode(color, depth, team, (left, top))
            key, face = self.entry_views[entry]
            info.update(case=key, phase=self.phase, facing=face, view_entry=entry,
                        tile_wh=[width, height], depth_offset=100.*[p[0] for p in plan.placements].index(entry),
                        native_qualification_is_separate=True)
            self.rows.append(info)
            result[key, face] = (packet, info, (color, depth, team))
        self._batch_reports.append(dict(width=width, height=height, entries=len(plan.placements),
            max_contexts=self.max_contexts, placements=[list(p) for p in plan.placements],
            original_clip_end=self.original_clip_end, requested_clip_end=requested_clip,
            actual_clip_end=actual_clip, actual_ortho_scale=float(self.cam.cam.data.ortho_scale)))
        return result

    def batch_faces(self, requested=None):
        if self.phase is None:
            raise RuntimeError("Snapshot a native pose before batching facings")
        if requested is None:
            entries = list(self.entry_views)
        else:
            lookup = {pair: entry for entry, pair in self.entry_views.items()}
            entries = []
            for selected in requested:
                if isinstance(selected, tuple) and len(selected) == 2:
                    selected = lookup.get(selected)
                entries.append(selected)
        if not entries or len(entries) != len(set(entries)) or any(e not in self.entry_views for e in entries):
            raise ValueError("Unique explicitly staged case/facing entries required")
        boxes = self._boxes(entries)
        if sum(w*h for _, _, w, h in boxes.values()) > self.max_output_pixels:
            raise ValueError("Retained native crops exceed bounded output-pixel allowance")
        plans = plan_batches(boxes, width=self.tile_width, max_pixels=self.max_pixels,
                             max_entries=self.max_contexts)
        result, self._batch_reports = {}, []
        for plan in plans:
            result.update(self._render_group(plan, boxes))
        self.face = None
        return result

    def diagnostics(self):
        value = super().diagnostics()
        value.update(frozen_batch=False, case_face_batch_policy="native-case-face-packed-v1",
                     base_contexts=list(self.base_cases) if hasattr(self, "base_cases") else list(self.cases),
                     staged_case_faces=len(getattr(self, "entry_views", {})),
                     requested_max_contexts=self.max_contexts,
                     render_calls=getattr(self, "_render_calls", 0),
                     last_batches=getattr(self, "_batch_reports", []),
                     native_precision_and_output_qualified=False)
        return value
