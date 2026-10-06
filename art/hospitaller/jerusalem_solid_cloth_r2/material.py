"""Solid outer cloth and quartered tabard using the approved R4 dye recipe."""
import importlib.util
from pathlib import Path

import bpy
import numpy as np


ROOT = Path(__file__).resolve().parents[3]


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


looks = module(ROOT / "art/hospitaller/mounted_lance_r1/looks.py", "r1_looks")
r4 = module(ROOT / "art/hospitaller/team_colour_r4/material.py", "r4_dye")


def linear(srgb):
    return tuple(v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in srgb)


def deep_image(source, mask_image, rgb, black):
    w, h = source.size
    pixels = np.empty(w*h*4, dtype=np.float32)
    source.pixels.foreach_get(pixels)
    pixels = pixels.reshape(h, w, 4)
    mask_pixels = np.empty(w*h*4, dtype=np.float32)
    mask_image.pixels.foreach_get(mask_pixels)
    mask = mask_pixels.reshape(h, w, 4)[:, :, 0] > .5
    assert mask.any() and not mask.all()
    r4.BASE_SRGB = .13 if black else .26
    neutral = r4.neutral_pixels(pixels, mask, bpy.data.images)
    dyed = neutral.copy()
    # Native tint is encoded RGB multiplication; match it before image decoding.
    dyed[:, :, :3][mask] *= np.array(rgb, dtype=np.float32)
    assert np.array_equal(dyed[~mask], pixels[~mask])
    image = bpy.data.images.new("Jerusalem R2 | R4 deep native dye", w, h, alpha=True)
    image.colorspace_settings.name = "sRGB"
    image.pixels.foreach_set(dyed.ravel())
    image.update()
    image.pack()
    return image, dict(r4.REPORT)


def rider(base, rgb, dye, emblem, uv_name, quartered):
    mat = base.copy()
    mat.name = base.name + " | Jerusalem R2 " + ("quartered" if quartered else "solid")
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    source = shader.inputs["Base Color"].links[0].from_socket
    cross = source.node if source.node.type == "MIX_RGB" else None
    diffuse = cross.inputs[1].links[0].from_socket if cross else source
    uv = nodes.new("ShaderNodeUVMap")
    uv.uv_map = uv_name
    for node in nodes:
        if node.type == "TEX_IMAGE":
            if not node.inputs["Vector"].is_linked:
                links.new(uv.outputs[0], node.inputs["Vector"])
            if node.image and "recovered print" in node.image.name:
                node.image = emblem
        elif node.type == "NORMAL_MAP" and node.space == "TANGENT":
            node.uv_map = uv_name
    mask = next(n.outputs["Color"] for n in nodes if n.type == "TEX_IMAGE" and n.image
                and "cloth UV mask candidate" in n.image.name)
    if quartered:
        anatomy = nodes.new("ShaderNodeVertexColor")
        anatomy.layer_name = "Mounted textile anatomy gate"
        mask = looks.math(nodes, links, "MULTIPLY", mask, anatomy.outputs["Color"])
    deep = nodes.new("ShaderNodeTexImage")
    deep.image = dye
    links.new(uv.outputs[0], deep.inputs["Vector"])
    field = looks.quarter(nodes, links, "Jerusalem quarter UV") if quartered else 1
    fabric = looks.mix(nodes, links, field, diffuse, deep.outputs["Color"])
    result = looks.mix(nodes, links, mask, diffuse, fabric)
    if cross:
        print_mask = looks.math(nodes, links, "MULTIPLY", cross.inputs[0].links[0].from_socket, mask)
        base_srgb = r4.BASE_SRGB
        pigment = looks.mix(nodes, links, field, (*linear([v*base_srgb for v in rgb]), 1), (.8,.8,.8,1))
        result = looks.mix(nodes, links, print_mask, result, pigment)
    links.new(result, shader.inputs["Base Color"])
    return mat


def kit(base, rgb, black, emblem):
    mat = base.copy()
    mat.name = "Jerusalem R2 kit | deep counterchanged quarters"
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    field = looks.quarter(nodes, links, "Jerusalem quarter UV")
    white = (.67,.67,.64,1)
    dark = (*linear([v*(.13 if black else .26) for v in rgb]), 1)
    ground = looks.mix(nodes, links, field, white, dark)
    pigment = looks.mix(nodes, links, field, dark, white)
    image = nodes.new("ShaderNodeTexImage")
    image.image = emblem
    image.extension = "CLIP"
    uv = nodes.new("ShaderNodeUVMap")
    uv.uv_map = "Emblem UV"
    links.new(uv.outputs[0], image.inputs["Vector"])
    result = looks.mix(nodes, links, image.outputs["Color"], ground, pigment)
    links.new(result, shader.inputs["Base Color"])
    return mat
