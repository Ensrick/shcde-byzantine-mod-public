"""Private donor-derived Templar look; white textured cloth, cross-only native tint."""
import bpy
import numpy as np

REPORT = {}
GLYPH = None
MASK_WORLD_BLACK = True


def neutral_pixels(original, cloth_uv, images):
    global GLYPH
    donor = images["Templar_Base_color.png"]
    data = np.empty(original.size, dtype=np.float32)
    donor.pixels.foreach_get(data)
    data = data.reshape(original.shape)
    h, w = data.shape[:2]
    # The donor's left arm extends into UV padding. Reflect the undistorted
    # right half of the painted cross to recover a square shoulder/chest print.
    rgb = data[:, :, :3]
    red = np.clip((rgb[:, :, 0] - np.maximum(rgb[:, :, 1], rgb[:, :, 2])) / .28, 0, 1)
    cx, cy = round(w * 1144 / 1600), round(h * (1 - 1199 / 1600))
    radius = round(w * 80 / 1600)
    yy, xx = np.mgrid[-radius:radius+1, -radius:radius+1]
    glyph = red[cy+yy, cx+np.abs(xx)]
    assert (glyph > .5).sum() > glyph.size * .25
    GLYPH = images.new("Templar original donor cross | recovered print", glyph.shape[1], glyph.shape[0], alpha=True)
    GLYPH.colorspace_settings.name = "Non-Color"
    pixels = np.ones((*glyph.shape, 4), dtype=np.float32)
    pixels[:, :, :3] = glyph[:, :, None]
    GLYPH.pixels.foreach_set(pixels.ravel())
    GLYPH.update()
    GLYPH.pack()

    changed = original.copy()
    # Restore donor white cloth only on the named garment UV region. Remove
    # the old printed red texels before applying the fabric-bound new print.
    white = data.copy()
    white_cloth = cloth_uv & (red < .05)
    cloth_median = np.median(rgb[white_cloth], axis=0)
    white[:, :, :3][cloth_uv & (red > .05)] = cloth_median
    changed[:, :, :3][cloth_uv] = white[:, :, :3][cloth_uv]
    assert np.array_equal(changed[~cloth_uv], original[~cloth_uv])
    REPORT.update(look="Templar", neutralClothSRGB=cloth_median.tolist(),
                  changedClothQuantiles=np.quantile(changed[:, :, :3][cloth_uv], [.05, .5, .95], axis=0).tolist(),
                  clothUVTexels=int(cloth_uv.sum()), crossTexels=int((glyph > .5).sum()),
                  crossSource="Embedded Templar_Base_color.png, undistorted right half reflected; no generated artwork",
                  whiteClothNotTeamTinted=True, teamRegion="Chest and left-shoulder crosses only",
                  clothSpecular=.16, nonClothDiffuseExact=True)
    return changed


def match_material(mat, cloth_signal):
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    spec = shader.inputs["Specular IOR Level"].default_value
    mix = nodes.new("ShaderNodeMath")
    mix.name = "Templar cloth-only matched reflectance"
    mix.operation = "MULTIPLY_ADD"
    links.new(cloth_signal, mix.inputs[0])
    mix.inputs[1].default_value = .16 - spec
    mix.inputs[2].default_value = spec
    links.new(mix.outputs[0], shader.inputs["Specular IOR Level"])
    normal = next(n for n in nodes if n.type == "NORMAL_MAP")
    normal.inputs["Strength"].default_value = 1.0
    if "Body" not in mat.name:
        normal.uv_map = "Tabard cloth UV"
    for n in nodes:
        if n.type == "TEX_IMAGE" and n.image and n.image.name == "Cross_of_the_Knights_Hospitaller.svg.webp":
            n.image = GLYPH
    colour = shader.inputs["Base Color"].links[0].from_node
    if colour.type == "MIX_RGB":
        colour.inputs[2].default_value = (.80, .80, .80, 1)


def team_signal(mat, unused_cloth_signal):
    nodes = mat.node_tree.nodes
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    source = shader.inputs["Base Color"].links[0].from_node
    if source.type == "MIX_RGB":
        assert source.inputs[0].is_linked
        return source.inputs[0].links[0].from_socket
    zero = nodes.new("ShaderNodeValue")
    zero.name = "White cape: no team tint"
    zero.outputs[0].default_value = 0
    return zero.outputs[0]
