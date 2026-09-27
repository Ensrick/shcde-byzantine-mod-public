"""Look 2's outfit (vanguard_gear.LOOK "2"; NOTES.md, "Look 2"), at render time only: Sol's shared outfit is never
edited, and everything here is undone before any save (strip) and redone after.

  - The lamellar ends at the belt (the author, 2026-09-27: "make his lamellar vest actually not extend below the
    belt"; the lead: nothing of it below the belt, front, back or sides; the belt stays and the padded coat shows
    below it). His belt is the tunic's band round Male_Peasant_Body at the buckle (rest z 0.93-1.00). The
    plates hang in rows 4.6 cm tall; the three rows at and under the belt (their lowest rest z 0.849, 0.907 and
    0.967) are hidden, so the row above it (1.027-1.073) is the coat's lowest; the coat's cloth under the plates
    is kept down to its row at 0.999, a 3 cm hem of the lamellar's backing that meets the belt's top. With the
    row over the belt kept instead, the belt hid behind it all round but for a sliver at the front. Each is an
    inverted Mask modifier on its own vertex group, first in the stack (as gear_kit.create_hide_region).
  - Team colour on the padded coat where it shows (the author: "Maybe just he padded coat under the lamellar, so
    not the sleeves, just the shoulders and skirt"): its padded linen on his body (Male_Peasant_Body's second
    material, which shows at the shoulders; its faces the arm bones lead are the coat's sleeves, and take the
    sleeves' brown) and its skirt below the belt (the tunic's faces wholly under rest z SKIRT_TOP whose texture is
    mostly light, at the face's middle and toward its corners: the dark belt and the skirt's dark bands keep
    their colour), as the kite shield's leather (prepare_kite_shield.py):
    each carries team_colour = 1 and shows "neutral" (the texture's brightness as grey, its middle at TEAM_BASE
    linear, its spread softened to the power TEAM_CONTRAST: the atlas's colour pass) or "sample" (that grey as the
    game tints it in palette 1: the reviews).
  - The browns (the author: "make the pants on the Vanguard match the sleeves", then "let's have the boots be a
    darker brown, the pants and sleeves be a slightly lighter brown"): the sleeves (the padded forearm sleeves,
    the padded coat's upper sleeves and the tunic's under them) and the trousers one brown, SLEEVES (a little
    lighter than the padded sleeves' own), the boots BOOTS (darker than their own); each keeps its texture's light
    and shade (its brightness about its middle, to the power RECOLOUR_CONTRAST). The belt keeps its own brown,
    between the two.

Each changed material is a copy with its own image, on the one object, so no other unit's outfit changes.

  import outfit_look          # vanguard_gear.install does this in look 2
  outfit_look.install("sample")
"""

import bpy
import numpy as np
from bpy.app.handlers import persistent

KEY = "vanguard_look2"
PLATES, COAT, BODY = "Sol_Lamellar_Plates", "Sol_Lamellar_Coat", "Male_Peasant_Body"
PLATES_CUT = 1.02              # rest z (m): the plates whose lowest vertex lies below it are hidden (three rows)
COAT_CUT = 0.99                # rest z (m): the coat's cloth below it is hidden (its rows up to 0.979)
SKIRT_TOP = 1.0                # rest z (m): the tunic's light faces wholly below it are the skirt, up to the belt
DARK = 0.3                     # stored brightness: a tunic face mostly darker than this is the belt or a band
# the target browns, sRGB: the padded sleeves render about (0.27, 0.18, 0.11) now (their quilted image times
# Sol's multiply 0.34/0.36/0.39), the trousers (0.14, 0.08, 0.04), the boots (0.26, 0.19, 0.09), the belt
# (0.23, 0.15, 0.07)
SLEEVES = (0.33, 0.22, 0.14)
BOOTS = (0.16, 0.10, 0.055)
RECOLOUR = {"Byzantine_Padded_Sleeve_L": (0, SLEEVES), "Byzantine_Padded_Sleeve_R": (0, SLEEVES),
            "Male_Peasant_Arms": (0, SLEEVES), "Male_Peasant_Legs": (0, SLEEVES), "Male_Peasant_Feet": (0, BOOTS)}
RECOLOUR_CONTRAST = 1.0
# team colour, as prepare_kite_shield.py: the game multiplies the sprite by (1 - m) + m x team, m = the mask's red
# x TEAM_MASK_STRENGTH; the neutral albedo is TEAM_BASE (linear)
TEAM_BASE, TEAM_MASK_STRENGTH, TEAM_CONTRAST = 0.67, 0.76, 0.5
TEAM_SAMPLE = (0.800, 0.109, 0.219)             # the game's palette 1
_STATE = {"team": "sample", "on": False, "slots": [], "indices": None, "mods": [], "images": {}}


def srgb(c):
    return np.where(c > 0.0031308, 1.055 * np.power(np.clip(c, 0, None), 1 / 2.4) - 0.055, 12.92 * c)


def linear(c):
    return np.where(c > 0.04045, np.power((np.clip(c, 0, None) + 0.055) / 1.055, 2.4), c / 12.92)


def _pixels(img):
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    return px.reshape(h, w, 4), w, h


def _image(name, like, rgb_srgb):
    w, h = like.size
    img = bpy.data.images.new(name, w, h)
    px = np.concatenate([np.clip(rgb_srgb, 0.0, 1.0), np.ones(rgb_srgb.shape[:2] + (1,))], axis=2).astype(np.float32)
    img.pixels.foreach_set(px.ravel())
    img.pack()
    img[KEY] = 1
    return img


def _base_image(mat):
    return next(n.image for n in mat.node_tree.nodes if n.type == "TEX_IMAGE" and n.image
                and not any(k in n.image.name for k in ("ORM", "Normal", "Roughness")))


def _texels(me, faces, img):
    """The image's stored colours at the faces' corners (their UVs)."""
    px, w, h = _pixels(img)
    uv = me.uv_layers.active.data
    uvs = np.array([uv[i].uv[:] for f in faces for i in me.polygons[f].loop_indices]) % 1.0
    return px[(uvs[:, 1] * (h - 1)).astype(int), (uvs[:, 0] * (w - 1)).astype(int), :3]


def _lum(rgb_stored):
    return linear(rgb_stored) @ np.array([0.2126, 0.7152, 0.0722])


def recoloured(img, used, target, name):
    """`img` turned to `target` (sRGB): each texel's brightness about the median of `used` (the region's texels),
    to the power RECOLOUR_CONTRAST, times the target (in linear light)."""
    px, _w, _h = _pixels(img)
    mid = max(float(np.median(_lum(used))), 1e-4)
    ratio = np.power(np.clip(_lum(px[..., :3]) / mid, 0, None), RECOLOUR_CONTRAST)
    return _image(name, img, srgb(ratio[..., None] * linear(np.array(target))[None, None, :]))


def team_images(img, used, name):
    """"neutral" and "sample" versions of `img` (prepare_kite_shield.py's)."""
    px, _w, _h = _pixels(img)
    mid = max(float(np.median(_lum(used))), 1e-4)
    grey = np.clip(TEAM_BASE * np.power(np.clip(_lum(px[..., :3]) / mid, 0, None), TEAM_CONTRAST), 0.0, 1.0)
    neutral = np.repeat(srgb(grey)[..., None], 3, axis=2)
    sample = neutral * ((1.0 - TEAM_MASK_STRENGTH) + TEAM_MASK_STRENGTH * np.array(TEAM_SAMPLE))
    return _image(name + "_neutral", img, neutral), _image(name + "_sample", img, sample)


def _copy(mat, image, name, plain=False, team=False):
    """A copy of `mat` showing `image` as its base colour; `plain`: the image straight into the base colour (no
    multiply after it)."""
    new = mat.copy()
    new.name = name
    new[KEY] = 1
    nodes = new.node_tree.nodes
    tex = next(n for n in nodes if n.type == "TEX_IMAGE" and n.image == _base_image(mat))
    tex.image = image
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    if plain:
        new.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        for n in nodes:                             # Sol's multiply after the image (the sleeves' 0.34 grey): white
            if n.type == "MIX_RGB" and n.blend_type == "MULTIPLY":
                for i in n.inputs:
                    if i.type == "RGBA" and not i.is_linked:
                        i.default_value = (1.0, 1.0, 1.0, 1.0)
    nodes.active = tex
    if team:
        new["team_colour"] = 1.0
    return new


def _swap(obj, slot, mat):
    """Slot `slot` of obj's mesh onto `mat`, remembered for strip()."""
    me = obj.data
    _STATE["slots"].append((me, slot, me.materials[slot]))
    me.materials[slot] = mat


def lamellar_to_belt():
    """The inverted Mask modifiers on the plates' rows at and under the belt and the coat's cloth below its hem."""
    import bmesh
    plates = bpy.data.objects[PLATES]
    rest = np.array([tuple(plates.matrix_world @ v.co) for v in plates.data.vertices])
    bm = bmesh.new()
    bm.from_mesh(plates.data)
    bm.verts.ensure_lookup_table()
    seen, hide = set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack, comp = [v], []
        seen.add(v.index)
        while stack:
            x = stack.pop()
            comp.append(x.index)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen:
                    seen.add(y.index)
                    stack.append(y)
        if rest[comp][:, 2].min() < PLATES_CUT:
            hide += comp
    bm.free()
    coat = bpy.data.objects[COAT]
    crest = np.array([tuple(coat.matrix_world @ v.co) for v in coat.data.vertices])
    out = {}
    for obj, verts in ((plates, hide), (coat, np.where(crest[:, 2] < COAT_CUT)[0].tolist())):
        group = obj.vertex_groups.new(name="look2_below_belt")
        group.add(verts, 1.0, "REPLACE")
        mod = obj.modifiers.new("look2_hide:below_belt", "MASK")
        mod.mode, mod.vertex_group, mod.invert_vertex_group = "VERTEX_GROUP", group.name, True
        obj.modifiers.move(list(obj.modifiers).index(mod), 0)
        _STATE["mods"].append((obj, mod.name, group.name))
        out[obj.name] = len(verts)
    return out


def _arm_faces(obj, slot):
    """obj's faces on material `slot` whose vertices the upper or lower arm bones weigh most on (the padded
    coat's sleeves)."""
    names = {g.index: g.name for g in obj.vertex_groups}
    out = []
    for p in obj.data.polygons:
        if p.material_index != slot:
            continue
        weights = {}
        for v in p.vertices:
            for g in obj.data.vertices[v].groups:
                bone = names.get(g.group, "")
                weights[bone] = weights.get(bone, 0.0) + g.weight
        if weights and max(weights, key=weights.get).startswith(("upperarm", "lowerarm")):
            out.append(p.index)
    return out


def colours(team="sample"):
    """The team-coloured padded coat (its body at the shoulders, and the skirt) and the recoloured sleeves (the
    padded coat's own among them), trousers and boots."""
    out = {}
    body = bpy.data.objects[BODY]
    me = body.data
    rest = np.array([tuple(body.matrix_world @ v.co) for v in me.vertices])
    tunic, linen = me.materials[0], me.materials[1]
    px, w, h = _pixels(_base_image(tunic))
    uv = me.uv_layers.active.data
    skirt = []
    for p in me.polygons:
        if p.material_index != 0 or rest[list(p.vertices)][:, 2].max() > SKIRT_TOP:
            continue
        corners = np.array([uv[i].uv[:] for i in p.loop_indices])
        centre = corners.mean(axis=0)
        at = np.vstack([centre, centre + 0.75 * (corners - centre)]) % 1.0
        light = px[(at[:, 1] * (h - 1)).astype(int), (at[:, 0] * (w - 1)).astype(int), :3].mean(axis=1) > DARK
        if light.mean() >= 0.5:
            skirt.append(p.index)
    arm = set(_arm_faces(body, 1))
    torso = [p.index for p in me.polygons if p.material_index == 1 and p.index not in arm]
    teams = {}
    for label, mat, faces in (("skirt", tunic, skirt), ("linen", linen, torso)):
        neutral, sample = team_images(_base_image(mat), _texels(me, faces, _base_image(mat)), f"Vanguard_Look2_{label}")
        new = _copy(mat, sample, f"Vanguard_Look2_{label.title()}_Team", plain=True, team=True)
        new["team_images"] = {"neutral": neutral.name, "sample": sample.name}
        teams[label] = new
    sleeves_img = recoloured(_base_image(linen), _texels(me, sorted(arm), _base_image(linen)), SLEEVES,
                             "Vanguard_Look2_Linen_Sleeves")
    linen_sleeves = _copy(linen, sleeves_img, "Vanguard_Look2_Linen_Sleeves")
    _swap(body, 1, teams["linen"])
    indices = np.empty(len(me.polygons), dtype=np.int32)
    me.polygons.foreach_get("material_index", indices)
    _STATE["indices"] = (me, indices.copy(), len(me.materials))
    new_indices = indices.copy()
    for mat, faces in ((teams["skirt"], skirt), (linen_sleeves, sorted(arm))):
        me.materials.append(mat)
        new_indices[faces] = len(me.materials) - 1
    me.polygons.foreach_set("material_index", new_indices)
    me.update()
    out["team"] = {"shoulder faces": len(torso), "skirt faces": len(skirt), "coat sleeve faces": len(arm)}
    for name, (slot, target) in RECOLOUR.items():
        obj = bpy.data.objects[name]
        mat = obj.data.materials[slot]
        faces = [p.index for p in obj.data.polygons if p.material_index == slot]
        base = _base_image(mat)
        new_img = recoloured(base, _texels(obj.data, faces, base), target, f"Vanguard_Look2_{name}")
        _swap(obj, slot, _copy(mat, new_img, f"Vanguard_Look2_{name}"))
        out[name] = {"target_srgb": target, "was_srgb_mean": [round(float(x), 3) for x in _texels(obj.data, faces, base).mean(axis=0)]}
    team_colour(team)
    return out


def team_colour(team="sample"):
    """The team materials' image: "sample" (palette 1) or "neutral" (the atlas's grey)."""
    _STATE["team"] = team
    for mat in bpy.data.materials:
        images = mat.get("team_images") if mat.get(KEY) else None
        if images:
            tex = next(n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE")
            tex.image = bpy.data.images[images[team]]


def install(team="sample"):
    """The lamellar to the belt and the colours; the save guard registered. Returns what changed."""
    if _STATE["on"]:
        team_colour(team)
        return {"again": True}
    out = {"lamellar_hidden_vertices": lamellar_to_belt(), "colours": colours(team)}
    _STATE["on"] = True
    for handlers, fn in ((bpy.app.handlers.save_pre, _before_save), (bpy.app.handlers.save_post, _after_save)):
        if fn not in handlers:
            handlers.append(fn)
    bpy.context.view_layer.update()
    return out


def strip():
    """Everything back as Sol's files have it; the copies and their images out of bpy.data. Returns whether it
    was on."""
    was = _STATE["on"]
    for obj, mod_name, group_name in _STATE["mods"]:
        mod = obj.modifiers.get(mod_name)
        if mod is not None:
            obj.modifiers.remove(mod)
        group = obj.vertex_groups.get(group_name)
        if group is not None:
            obj.vertex_groups.remove(group)
    if _STATE["indices"] is not None:
        me, indices, count = _STATE["indices"]
        me.polygons.foreach_set("material_index", indices)
        while len(me.materials) > count:
            me.materials.pop(index=len(me.materials) - 1)
        me.update()
    for me, slot, mat in reversed(_STATE["slots"]):
        me.materials[slot] = mat
    for blocks in (bpy.data.materials, bpy.data.images):
        for block in [b for b in blocks if b.get(KEY)]:
            blocks.remove(block)
    _STATE.update(on=False, slots=[], indices=None, mods=[])
    return was


_WAS_ON = {"on": False}


@persistent
def _before_save(_path):
    _WAS_ON["on"] = strip()


@persistent
def _after_save(_path):
    if _WAS_ON["on"]:
        install(_STATE["team"])
