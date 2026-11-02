"""Bounded, provisional material transfer; no renderer or source-asset mutation.

This is an experiment, not a lossless-recolour claim. Cycles' component-pass
decomposition is described in https://docs.blender.org/manual/en/4.5/render/layers/passes.html .
Pass association MUST be calibrated against the same render's Combined output.
The caller supplies actual Base Color shader AOVs, not a colour-keyed image.
Changing albedo can change indirect illumination; reference reconstruction
alone cannot qualify transfer to a different material.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import hashlib
import json
import math
from pathlib import Path
from typing import Callable

import numpy as np


class UnsupportedMaterial(ValueError):
    pass


def _hash(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode("utf-8")).hexdigest()


def _value(value):
    if isinstance(value, (str, bool, int)) or value is None:
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise UnsupportedMaterial("Nonfinite shader value")
        return value
    try:
        return [_value(x) for x in value]
    except TypeError as exc:
        raise UnsupportedMaterial("Unsupported shader value") from exc


_NODES = {
    "BSDF_PRINCIPLED", "RGB", "VALUE", "TEX_IMAGE", "TEX_COORD", "MAPPING",
    "ATTRIBUTE", "VERTEX_COLOR", "MIX", "MIX_RGB", "MATH", "VECT_MATH",
    "RGBTOBW", "VALTORGB", "MAP_RANGE", "SEPRGB", "COMBRGB", "SEPARATE_COLOR",
    "COMBINE_COLOR", "SEPXYZ", "COMBXYZ", "NORMAL_MAP", "BUMP", "TEX_NOISE",
    "TEX_VORONOI", "TEX_GRADIENT", "TEX_WAVE", "BRIGHTCONTRAST", "GAMMA",
    "HUE_SAT", "INVERT", "VECTOR_ROTATE", "NEW_GEOMETRY", "OBJECT_INFO",
}
_DECORATION = {
    "rna_type", "name", "name_full", "label", "location", "width", "width_hidden",
    "height", "dimensions", "parent", "select", "hide", "show_options",
    "show_preview", "show_texture", "use_custom_color", "color", "warning_propagation",
    "inputs", "outputs", "internal_links", "type", "bl_idname", "bl_label",
    "bl_description", "bl_icon", "bl_static_type", "bl_width_default",
    "bl_width_min", "bl_width_max", "bl_height_default", "bl_height_min",
    "bl_height_max", "bl_rna", "id_data", "image", "texture_mapping", "color_mapping",
}


def _image_token(image, resolver: Callable[[str], str] | None):
    if image is None or getattr(image, "source", None) != "FILE" or image.is_dirty:
        raise UnsupportedMaterial("Only clean file-backed image textures are supported")
    digest = hashlib.sha256()
    packed = getattr(image, "packed_file", None)
    if packed is not None:
        if packed.size > 64 * 1024 * 1024:
            raise UnsupportedMaterial("Packed texture exceeds bounded fingerprint read")
        digest.update(packed.data)
    else:
        raw = image.filepath
        path = Path(resolver(raw) if resolver else raw)
        if not path.is_absolute() or not path.is_file():
            raise UnsupportedMaterial("Texture needs an existing resolved absolute path")
        with path.open("rb") as stream:
            while block := stream.read(1024 * 1024):
                digest.update(block)
    return dict(sha256=digest.hexdigest(), colorspace=image.colorspace_settings.name,
                alpha_mode=image.alpha_mode, size=list(image.size))


def _scalar_rna(owner):
    result = {}
    for prop in owner.bl_rna.properties:
        name = prop.identifier
        if name in _DECORATION:
            continue
        if prop.type in {"BOOLEAN", "INT", "FLOAT", "STRING", "ENUM"}:
            result[name] = _value(getattr(owner, name))
    return result


class _Graph:
    def __init__(self, resolver=None):
        self.resolver, self.memo, self.visiting = resolver, {}, set()

    def socket(self, socket):
        links = list(socket.links)
        if len(links) > 1:
            raise UnsupportedMaterial("Multiple incoming socket links")
        if links:
            link = links[0]
            return ("link", self.node(link.from_node), link.from_socket.identifier)
        if not hasattr(socket, "default_value"):
            raise UnsupportedMaterial("Unsupported shader socket default")
        return ("value", _value(socket.default_value))

    def node(self, node):
        key = node.as_pointer()
        if key in self.memo:
            return self.memo[key]
        if key in self.visiting or len(self.memo) + len(self.visiting) >= 128:
            raise UnsupportedMaterial("Cyclic or over-budget shader graph")
        if node.type not in _NODES or node.mute:
            raise UnsupportedMaterial("Unsupported or muted node: " + node.type)
        self.visiting.add(key)
        try:
            row = dict(type=node.type, properties=_scalar_rna(node),
                       inputs=[(s.identifier, self.socket(s)) for s in node.inputs])
            if node.type in {"RGB", "VALUE"}:
                row["constant_outputs"] = [(s.identifier, _value(s.default_value)) for s in node.outputs]
            if node.type == "TEX_IMAGE":
                row["image"] = _image_token(node.image, self.resolver)
            if node.type == "TEX_COORD" and node.object:
                row["object"] = dict(name=node.object.name_full,
                                     matrix=[list(v) for v in node.object.matrix_world])
            for name in ("texture_mapping", "color_mapping"):
                owner = getattr(node, name, None)
                if owner is not None:
                    row[name] = _scalar_rna(owner)
                    nested_ramp = getattr(owner, "color_ramp", None)
                    if nested_ramp is not None:
                        row[name]["color_ramp"] = dict(properties=_scalar_rna(nested_ramp),
                            elements=[(v.position, list(v.color)) for v in nested_ramp.elements])
            ramp = getattr(node, "color_ramp", None)
            if ramp is not None:
                row["ramp"] = dict(properties=_scalar_rna(ramp),
                                   elements=[(v.position, list(v.color)) for v in ramp.elements])
            token = _hash(row)
            self.memo[key] = token
            return token
        finally:
            self.visiting.remove(key)


@dataclass(frozen=True)
class MaterialSignature:
    """Surface-only identity, with albedo separated from the complete closure.

    Geometry, pose, UVs, camera, lights, sampling and opacity coverage must also
    match; this class deliberately does not claim to certify those inputs.
    """
    albedo: str | None
    closure: str | None
    issues: tuple[str, ...] = ()

    @classmethod
    def capture(cls, material, *, resolve_image_path=None):
        try:
            if not material.use_nodes:
                raise UnsupportedMaterial("Evaluate the actual temporary Principled material")
            outputs = [n for n in material.node_tree.nodes
                       if n.type == "OUTPUT_MATERIAL" and n.is_active_output]
            if len(outputs) != 1:
                raise UnsupportedMaterial("One active material output is required")
            output = outputs[0]
            if output.inputs["Volume"].is_linked or output.inputs["Displacement"].is_linked:
                raise UnsupportedMaterial("Volume or shader displacement requires separate rendering")
            links = list(output.inputs["Surface"].links)
            if len(links) != 1 or links[0].from_node.type != "BSDF_PRINCIPLED":
                raise UnsupportedMaterial("Only a directly connected single Principled surface is supported")
            bsdf = links[0].from_node
            if bsdf.mute:
                raise UnsupportedMaterial("Muted surface")
            # These closures are not safely represented by diffuse recolour.
            zeros = ("Metallic", "Subsurface Weight", "Transmission Weight", "Coat Weight",
                     "Sheen Weight")
            for name in zeros:
                sock = bsdf.inputs.get(name)
                if sock is None or sock.is_linked or sock.default_value != 0:
                    raise UnsupportedMaterial(name + " must be an unlinked zero")
            strength = bsdf.inputs.get("Emission Strength")
            emission = bsdf.inputs.get("Emission Color")
            if strength is None or emission is None or strength.is_linked or emission.is_linked:
                raise UnsupportedMaterial("Known zero emission required")
            if strength.default_value != 0 and any(emission.default_value[k] != 0 for k in range(3)):
                raise UnsupportedMaterial("Emission requires separate rendering")
            alpha = bsdf.inputs["Alpha"]
            if alpha.is_linked or alpha.default_value != 1:
                raise UnsupportedMaterial("Opaque alpha=1 required")
            tint = bsdf.inputs.get("Specular Tint")
            if tint is None or tint.is_linked:
                raise UnsupportedMaterial("Known neutral specular tint required")
            neutral = _value(tint.default_value)
            if neutral != 0 and neutral not in ([1, 1, 1], [1, 1, 1, 1]):
                raise UnsupportedMaterial("Albedo-dependent specular tint requires separate rendering")
            graph = _Graph(resolve_image_path)
            albedo = _hash(graph.socket(bsdf.inputs["Base Color"]))
            closure = _hash(dict(surface=_scalar_rna(bsdf),
                                 output=_scalar_rna(output),
                                 cycles=_scalar_rna(material.cycles) if hasattr(material, "cycles") else {},
                                 inputs=[(s.identifier, graph.socket(s)) for s in bsdf.inputs
                                         if s.name != "Base Color"],
                                 material={k: _value(getattr(material, k)) for k in
                                           ("surface_render_method", "use_backface_culling")
                                           if hasattr(material, k)}))
            return cls(albedo, closure)
        except (UnsupportedMaterial, ValueError, TypeError, AttributeError, KeyError) as exc:
            return cls(None, None, (str(exc),))


@dataclass(frozen=True)
class TransferDecision:
    mode: str
    reasons: tuple[str, ...]
    native_validation_required: bool = True
    lossless_material_change_proven: bool = False


def classify(base: MaterialSignature, target: MaterialSignature) -> TransferDecision:
    issues = base.issues + target.issues
    if issues:
        return TransferDecision("separate_context", issues)
    if not base.closure or not base.albedo or not target.closure or not target.albedo:
        return TransferDecision("separate_context", ("Missing complete surface fingerprints",))
    if base.closure != target.closure:
        return TransferDecision("separate_context", ("Non-albedo closure inputs differ",))
    if base.albedo == target.albedo:
        return TransferDecision("identical_material", ("Same albedo and closure; geometry/context still need proof",))
    return TransferDecision("diffuse_transfer_pilot", (
        "Opaque nonmetal Principled; only Base Color differs",
        "Indirect/self-reflected illumination may change; compare native target render",
    ))


RECIPE_GROUPS = {
    "horse_uv_coats": dict(candidates=["Bay", "IronGrey", "Chestnut", "Palomino", "White"],
        excludes=["Black"],
        source="art/horse/kenchoo_coats/apply_coat.py and six_coats_r49/material_coats.py",
        caveat="Black changes Specular IOR Level by .35; actual closure classification overrides these names"),
    "owner_team_depth": dict(source="art/cataphract/review/variant_fit_finish_r114/materials.py",
        caveat="Base Color .43 multiplier only; opaque nonmetal regions are pilot candidates"),
    "shield_paint": dict(source="art/cataphract/review/variant_fit_finish_r114/materials.py",
        caveat="Same geometry/UV and nonmetal closure only; fixed gold-to-white artwork is a Base Color change"),
    "metal_finishes": dict(source="art/cataphract/review/variant_palette_r113/helpers.py",
        caveat="Steel/gold remain separate contexts; metal Base Color affects specular response"),
}


class Association(str, Enum):
    STRAIGHT = "straight"
    COVERAGE_WEIGHTED = "coverage_weighted"
    ALPHA_PREMULTIPLIED = "alpha_premultiplied"


@dataclass(frozen=True)
class AovFrame:
    alpha: np.ndarray
    coverage: np.ndarray
    albedo: np.ndarray
    direct: np.ndarray
    indirect: np.ndarray
    combined: np.ndarray | None = None
    specular: np.ndarray | None = None
    albedo_association: Association = Association.COVERAGE_WEIGHTED
    direct_association: Association = Association.COVERAGE_WEIGHTED
    indirect_association: Association = Association.COVERAGE_WEIGHTED
    specular_association: Association = Association.ALPHA_PREMULTIPLIED


@dataclass(frozen=True)
class TransferBudget:
    maximum_pixels: int = 1024 * 1024
    maximum_resident_bytes: int = 128 * 1024 * 1024
    chunk_rows: int = 16


@dataclass(frozen=True)
class TransferResult:
    rgba: np.ndarray
    estimated_resident_bytes: int
    maximum_scratch_pixels: int
    minimum_rgb: float
    maximum_rgb: float
    native_target_validation_required: bool = True
    indirect_transport_recomputed: bool = False
    reference_residual_by_construction: bool = False


class DiffuseTransfer:
    """Explicit linear pass association with row-bounded temporary arrays.

    Supply exactly one residual source: Combined premultiplied RGB, or actual
    specular radiance with its declared association. Combined-minus-diffuse
    preserves the measured reference residual, not the target's unknown GI.
    Its same-albedo result is algebraic and CANNOT calibrate pass association.
    Use actual separate specular passes for that independent calibration.
    No tone curve, clipping, gamma, alpha repair or guessed target albedo occurs.
    """
    def __init__(self, budget=TransferBudget()):
        if any(type(v) is not int or v <= 0 for v in
               (budget.maximum_pixels, budget.maximum_resident_bytes, budget.chunk_rows)):
            raise ValueError("Positive integer transfer budgets required")
        self.budget = budget

    @staticmethod
    def _array(a, shape, *, rgb=False):
        if not isinstance(a, np.ndarray) or a.dtype != np.float32:
            raise ValueError("AOVs must be float32 NumPy arrays; implicit full-frame casts refused")
        if (rgb and (a.ndim != 3 or a.shape[:2] != shape or a.shape[2] not in (3, 4))) or (not rgb and a.shape != shape):
            raise ValueError("AOV dimensions/channels differ")

    @staticmethod
    def _straight(value, alpha, coverage, association):
        association = Association(association)
        if association == Association.STRAIGHT:
            return value
        weight = coverage if association == Association.COVERAGE_WEIGHTED else alpha
        return np.divide(value, weight[..., None], out=np.zeros_like(value),
                         where=weight[..., None] > 0)

    def reconstruct(self, frame: AovFrame, target_albedo: np.ndarray, *,
                    target_association=Association.COVERAGE_WEIGHTED) -> TransferResult:
        if not isinstance(frame.alpha, np.ndarray) or frame.alpha.ndim != 2:
            raise ValueError("Beauty alpha must be a two-dimensional float32 field")
        h, w = shape = frame.alpha.shape
        if h <= 0 or w <= 0 or h * w > self.budget.maximum_pixels:
            raise ValueError("Transfer tile exceeds pixel budget")
        if (frame.combined is None) == (frame.specular is None):
            raise ValueError("Provide exactly one measured Combined or specular residual source")
        scalars = [frame.alpha, frame.coverage]
        rgb = [frame.albedo, frame.direct, frame.indirect, target_albedo,
               frame.combined if frame.combined is not None else frame.specular]
        for a in scalars:
            self._array(a, shape)
        for a in rgb:
            self._array(a, shape, rgb=True)
        # Charge retained NumPy backing stores, not merely RGB view lengths.
        roots = {}
        for a in scalars + rgb:
            root = a
            while isinstance(root.base, np.ndarray):
                root = root.base
            owner = root.base
            if isinstance(owner, memoryview):
                owner = owner.obj
            if owner is None:
                roots[id(root)] = root.nbytes
            elif isinstance(owner, (bytes, bytearray)):
                roots[id(owner)] = len(owner)
            else:
                raise ValueError("Opaque external AOV backing store has no bounded ownership proof")
        scratch_pixels = min(h, self.budget.chunk_rows) * w
        resident = sum(roots.values()) + h * w * 16 + scratch_pixels * 256
        if resident > self.budget.maximum_resident_bytes:
            raise ValueError("Input backing stores/output/row scratch exceed resident transfer budget")
        for association in (frame.albedo_association, frame.direct_association,
                            frame.indirect_association, frame.specular_association, target_association):
            Association(association)
        out = np.empty((h, w, 4), dtype=np.float32)
        low, high = math.inf, -math.inf
        for y in range(0, h, self.budget.chunk_rows):
            sl = slice(y, min(y + self.budget.chunk_rows, h))
            alpha, weight = frame.alpha[sl], frame.coverage[sl]
            fields = [a[sl] for a in scalars + rgb]
            if any(not np.isfinite(a).all() for a in fields):
                raise ValueError("Nonfinite transfer input")
            if any(np.any(a[sl, :, :3] < 0) or np.any(a[sl, :, :3] > 64) for a in rgb):
                raise ValueError("Input radiance/albedo outside finite native bounds")
            if np.any(alpha < 0) or np.any(alpha > 1.001) or np.any(weight < 0) or np.any(weight > 1.001):
                raise ValueError("Invalid beauty alpha or native constant-AOV coverage")
            if np.any((alpha > 0) & (weight <= 0)):
                raise ValueError("Covered beauty pixel has no actual AOV coverage")
            if frame.combined is not None and frame.combined.shape[2] == 4:
                if not np.array_equal(frame.combined[sl, :, 3], alpha):
                    raise ValueError("Combined alpha differs from supplied beauty alpha")
            direct = self._straight(frame.direct[sl, :, :3], alpha, weight, frame.direct_association)
            indirect = self._straight(frame.indirect[sl, :, :3], alpha, weight, frame.indirect_association)
            light = direct + indirect
            target = self._straight(target_albedo[sl, :, :3], alpha, weight, target_association)
            radiance = target * light * alpha[..., None]
            if frame.combined is not None:
                base = self._straight(frame.albedo[sl, :, :3], alpha, weight, frame.albedo_association)
                radiance += frame.combined[sl, :, :3] - base * light * alpha[..., None]
            else:
                specular = self._straight(frame.specular[sl, :, :3], alpha, weight, frame.specular_association)
                radiance += specular * alpha[..., None]
            if not np.isfinite(radiance).all():
                raise ValueError("Transfer overflow/nonfinite radiance")
            out[sl, :, :3] = radiance
            out[sl, :, 3] = alpha  # Preserve actual beauty alpha, not coverage.
            low, high = min(low, float(radiance.min())), max(high, float(radiance.max()))
        return TransferResult(out, resident, scratch_pixels, low, high,
                              reference_residual_by_construction=frame.combined is not None)


def combine_lobe(color, direct, indirect, alpha, coverage, *,
                 color_association=Association.COVERAGE_WEIGHTED,
                 direct_association=Association.COVERAGE_WEIGHTED,
                 indirect_association=Association.COVERAGE_WEIGHTED,
                 budget=TransferBudget()):
    """Recompose e.g. Glossy Color*(Glossy Direct+Glossy Indirect).

    The zero residual is a four-byte broadcast view, not a full-frame buffer.
    The returned RGB is alpha-premultiplied, and must be compared with Combined
    alongside the diffuse lobe before selecting native pass conventions.
    """
    if not isinstance(alpha, np.ndarray) or alpha.ndim != 2:
        raise ValueError("Two-dimensional alpha required")
    zero = np.broadcast_to(np.array(0, dtype=np.float32), (*alpha.shape, 3))
    frame = AovFrame(alpha, coverage, color, direct, indirect, specular=zero,
                     albedo_association=color_association,
                     direct_association=direct_association,
                     indirect_association=indirect_association)
    return DiffuseTransfer(budget).reconstruct(frame, color, target_association=color_association)
