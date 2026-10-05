"""One reversible tabard-derived cloth finish; no geometry or motion edits."""
import numpy as np
import os

BASE_SRGB = float(os.environ.get("HOSPITALLER_CLOTH_BASE_SRGB", ".26"))
assert .05 <= BASE_SRGB <= .4
CLOTH_SPECULAR = .16
REPORT = {}


def neutral_pixels(original, cloth_uv, images):
    donor = next(im for im in images if im.name == "Templar_Base_color.png")
    assert tuple(donor.size) == (original.shape[1], original.shape[0])
    pixels = np.empty(original.size, dtype=np.float32)
    donor.pixels.foreach_get(pixels)
    pixels = pixels.reshape(original.shape)
    value = pixels[:, :, :3].mean(axis=2)
    centre = float(np.median(value[cloth_uv]))
    # Keep the donor's wear/weave variation rather than replacing it with flat grey.
    tone = np.clip(BASE_SRGB * value / centre, BASE_SRGB * .65, BASE_SRGB * 1.35)
    changed = original.copy()
    changed[:, :, :3][cloth_uv] = np.repeat(tone[:, :, None], 3, axis=2)[cloth_uv]
    assert np.array_equal(changed[~cloth_uv], original[~cloth_uv])
    REPORT.update({"clothTexels": int(cloth_uv.sum()), "neutralClothSRGB": BASE_SRGB,
                   "donorClothMedian": centre, "donorTexture": donor.name,
                   "changedClothQuantiles": np.quantile(tone[cloth_uv], [.05,.5,.95]).tolist(),
                   "nonClothTexelsExact": True, "clothSpecular": CLOTH_SPECULAR, "normalStrength": 1.0})
    return changed


def match_material(mat, mask):
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    normal = next(n for n in nodes if n.type == "NORMAL_MAP")
    before_spec = float(shader.inputs["Specular IOR Level"].default_value)
    before_normal = float(normal.inputs["Strength"].default_value)
    # Preserve the original non-cloth/cross response on the shared Body material.
    spec = nodes.new("ShaderNodeMath"); spec.operation = "MULTIPLY_ADD"
    spec.name = "R4 common cloth reflectance (garment mask only)"
    links.new(mask, spec.inputs[0])
    spec.inputs[1].default_value = CLOTH_SPECULAR - before_spec
    spec.inputs[2].default_value = before_spec
    links.new(spec.outputs[0], shader.inputs["Specular IOR Level"])
    normal.inputs["Strength"].default_value = 1.0
    if "Body" not in mat.name:
        normal.uv_map = "Tabard cloth UV"
    REPORT.setdefault("materials", []).append({"name": mat.name, "specularBefore": before_spec,
                                               "normalBefore": before_normal, "normalAfter": 1.0,
                                               "clothSpecularAfter": CLOTH_SPECULAR})
