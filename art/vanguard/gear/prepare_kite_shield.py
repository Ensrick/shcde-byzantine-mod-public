"""The author's kite shield ("Kite Shield / Каплевидный Щит" by mypPi, Sketchfab, CC BY 4.0) prepared as the
Vanguard's shield: one mesh in the old procedural kite shield's frame and height, its textures kept, its
leather and wood made team colour, written to art/vanguard/gear/_source/prepared/kite_shield.blend with its
measurements in kite_shield.json (the folder is git-ignored: the downloads stay out of git; NOTES.md).

  - Size: scaled uniformly to the old shield's height, HEIGHT (point to top); it comes out narrower.
  - Frame (build_vanguard.kite_shield's): +Y out of the face (the boss's side), +Z up the shield, +X across
    it. The model's straps sit on a leather pad across the back, a vertical strap at one end and a crossed
    one at the other; on the old frame the forearm runs along +X from the elbow (x -0.03) to the wrist
    (x +0.21), 6 cm behind the origin (measured on the idle, walk, run, throw and sword attacks). So the
    origin is the pad's centre, the crossed strap toward the hand, and the pad's back surface PAD_BACK
    behind the origin: 1.5 cm in front of the old board's back face, which the padded sleeve dipped into.
  - Materials: each part keeps its own base colour texture, downscaled to TEXTURE_PX (the model's metallic
    maps mark the rim and the boss as metal: those keep their look, with a steel sheen). The author
    (2026-09-27): "Make sure the shield surface uses team color for the non metallic parts." The face
    leather, the back's wood, the arm pad and the straps are team colour, as the Cataphract's plume
    (art/cataphract/b3/cat_common.py): their materials and the object carry team_colour = 1, and each has
    two images: "neutral", the texture's own brightness as grey with its middle at the plume's albedo
    TEAM_BASE (linear) and its spread softened (TEAM_CONTRAST), for the atlas, and "sample", that grey as
    the game tints it in palette 1, for the reviews. shield.py picks one.

Run once after unzipping kite-shield.zip into art/vanguard/gear/_source/kite_shield/ (NOTES.md), from the
repository root (Blender 4.4, headless):
  blender --background -t 2 --factory-startup --python-exit-code 1 --python art/vanguard/gear/prepare_kite_shield.py
"""

import json
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "_source" / "kite_shield"
OUT = HERE / "_source" / "prepared"
KEY = "kite_shield"
CREDIT = {"title": "Kite Shield / Каплевидный Щит", "author": "mypPi", "site": "Sketchfab",
          "url": "https://sketchfab.com/3d-models/kite-shield-bbf1b93fed3549c99ec673cf07578f77",
          "profile": "https://sketchfab.com/mypPi", "licence": "CC BY 4.0",
          "file": "kite-shield.zip (source/untitled.fbx and textures/)"}
HEIGHT = 1.17                                   # m, the old procedural kite shield (z -0.65 to +0.52)
PAD_BACK = -0.010                               # m, the pad's back surface along +Y from the origin
TEXTURE_PX = 1024
# the model's materials by part (its metallic maps: 1 on the rim and the boss, 0 elsewhere)
METAL = {"letner 4": "rim", "metal 1": "boss and rivets"}
TEAM = {"lether 3": "face leather", "wood": "back", "lether 1": "arm pad", "lether 2": "straps"}
TEXTURE = {"letner 4": "letner_4", "metal 1": "metal_1", "lether 3": "lether_3", "wood": "wood",
           "lether 1": "lether_1", "lether 2": "lether_2"}
# team colour, as art/cataphract/b3/cat_common.py: the game multiplies the sprite by (1 - m) + m x team,
# m = the mask's red x TEAM_MASK_STRENGTH; the neutral albedo is TEAM_BASE (linear)
TEAM_BASE, TEAM_MASK_STRENGTH = 0.67, 0.76
TEAM_SAMPLE = (0.800, 0.109, 0.219)             # the game's palette 1
# the grey follows the texture's brightness relative to its middle, raised to TEAM_CONTRAST: the dark leather
# and wood, lifted to the middle grey, would otherwise swing from 0.2 to white
TEAM_CONTRAST = 0.5
STEEL = (0.9, 0.3)                              # metallic, roughness: the rim and the boss (the helmets' sheen)
OLD = {"height_m": 1.17, "width_m": 0.63, "z_m": [-0.65, 0.52], "board_back_y_m": -0.025, "board_front_y_m": 0.035,
       "boss_front_y_m": 0.115}


def backup(path):
    if path.exists():
        n = 1
        while path.with_name(f"{path.name}.bak.v{n}").exists():
            n += 1
        path.rename(path.with_name(f"{path.name}.bak.v{n}"))


def srgb(c):
    return np.where(c > 0.0031308, 1.055 * np.power(np.clip(c, 0, None), 1 / 2.4) - 0.055, 12.92 * c)


def linear(c):
    return np.where(c > 0.04045, np.power((np.clip(c, 0, None) + 0.055) / 1.055, 2.4), c / 12.92)


def load_px(path):
    img = bpy.data.images.load(str(path))
    img.scale(TEXTURE_PX, TEXTURE_PX)
    px = np.empty(TEXTURE_PX * TEXTURE_PX * 4, dtype=np.float32)
    img.pixels.foreach_get(px)                  # the stored (sRGB) values
    return img, px.reshape(-1, 4)


def new_image(name, rgb_srgb):
    img = bpy.data.images.new(name, TEXTURE_PX, TEXTURE_PX)
    px = np.concatenate([np.clip(rgb_srgb, 0.0, 1.0), np.ones((len(rgb_srgb), 1))], axis=1).astype(np.float32)
    img.pixels.foreach_set(px.ravel())
    img.pack()
    img["gear_model"] = KEY
    return img


def sample_at_uvs(px, uvs):
    """The texture's pixels (rows of RGBA) at the given UVs (nearest)."""
    ij = np.clip((np.asarray(uvs) * TEXTURE_PX).astype(int), 0, TEXTURE_PX - 1)
    return px[ij[:, 1] * TEXTURE_PX + ij[:, 0]]


def material(name, image, metallic, roughness, team):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = image
    bsdf = nodes["Principled BSDF"]
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    mat.metallic, mat.roughness = metallic, roughness      # what the Workbench renderer reads
    nodes.active = tex
    mat["gear_model"] = KEY
    if team:
        mat["team_colour"] = 1.0
    return mat


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(SOURCE / "source" / "untitled.fbx"))
    src = next(o for o in bpy.data.objects if o.type == "MESH")
    me = src.data.copy()
    me.transform(src.matrix_world)              # x through the board (the boss at +x), y across, z up
    me.name = "Kite_Shield_Model"
    co = np.array([v.co[:] for v in me.vertices])
    native = {"height": float(np.ptp(co[:, 2])), "width": float(np.ptp(co[:, 1])), "depth": float(np.ptp(co[:, 0]))}
    scale = HEIGHT / native["height"]
    names = [m.name for m in me.materials]
    pad = np.array([p.center[:] for p in me.polygons if names[p.material_index] == "lether 1"])
    pad_y, pad_z = float(pad[:, 1].mean()), float(pad[:, 2].mean())
    tree = BVHTree.FromPolygons([v.co for v in me.vertices], [p.vertices for p in me.polygons])
    hit = tree.ray_cast(Vector((-5.0, pad_y, pad_z)), Vector((1.0, 0.0, 0.0)), 10.0)
    assert hit[0] is not None and names[me.polygons[hit[2]].material_index] == "lether 1", "the pad is not first from behind"
    pad_back_x = hit[0].x
    # model -> prop: prop +Y = model +x (the face), prop +Z = model +z (up), prop +X = model -y (the crossed strap,
    # at model -y, toward the hand)
    rot = Matrix(((0.0, -1.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0))).to_4x4()
    origin = Vector((pad_back_x - PAD_BACK / scale, pad_y, pad_z))
    me.transform(Matrix.Scale(scale, 4) @ rot @ Matrix.Translation(-origin))
    me.update()

    # materials: the base colour of each part; the team parts as neutral and sample images
    uv = me.uv_layers.active.data
    loops_by_mat = {}
    for p in me.polygons:
        loops_by_mat.setdefault(p.material_index, []).extend(uv[i].uv[:] for i in p.loop_indices)
    team_rgb = np.array(TEAM_SAMPLE)
    report_mats = {}
    new_mats = []
    for i, name in enumerate(names):
        img, px = load_px(SOURCE / "textures" / f"{TEXTURE[name]}_albedo.jpg")
        if name in METAL:
            img.name = f"Kite_Shield_{TEXTURE[name]}_albedo"
            img.pack()
            img["gear_model"] = KEY
            new_mats.append(material(f"Kite_Shield_{METAL[name].split()[0].title()}", img, *STEEL, team=False))
            report_mats[name] = {"part": METAL[name], "team_colour": False}
            continue
        lum = linear(px[:, :3]) @ np.array([0.2126, 0.7152, 0.0722])
        used = linear(sample_at_uvs(px, loops_by_mat[i])[:, :3]) @ np.array([0.2126, 0.7152, 0.0722])
        mid = max(float(np.median(used)), 1e-4)
        k = TEAM_BASE / mid
        grey = np.clip(TEAM_BASE * np.power(lum / mid, TEAM_CONTRAST), 0.0, 1.0)
        neutral_srgb = np.repeat(srgb(grey)[:, None], 3, axis=1)
        sample_srgb = neutral_srgb * ((1.0 - TEAM_MASK_STRENGTH) + TEAM_MASK_STRENGTH * team_rgb)
        stem = TEXTURE[name]
        neutral = new_image(f"Kite_Shield_{stem}_neutral", neutral_srgb)
        sample = new_image(f"Kite_Shield_{stem}_sample", sample_srgb)
        bpy.data.images.remove(img)
        mat = material(f"Kite_Shield_{TEAM[name].split()[-1].title()}", sample, 0.0, 0.7, team=True)
        mat["team_images"] = {"neutral": neutral.name, "sample": sample.name}
        new_mats.append(mat)
        used_grey = np.clip(TEAM_BASE * np.power(used / mid, TEAM_CONTRAST), 0, 1)
        report_mats[name] = {"part": TEAM[name], "team_colour": True, "brightness_scale": round(k, 3),
                             "neutral_linear_p10_p50_p90": [round(float(np.percentile(used_grey, q)), 3) for q in (10, 50, 90)]}
    for i, mat in enumerate(new_mats):
        me.materials[i] = mat
    me["gear_model"] = KEY
    me["team_colour"] = 1.0
    me["gear_source"] = f"{CREDIT['title']} by {CREDIT['author']} ({CREDIT['site']}, {CREDIT['licence']}), {CREDIT['url']}"

    co = np.array([v.co[:] for v in me.vertices])
    board = np.array([v.co[:] for p in me.polygons if names[p.material_index] in ("lether 3", "wood", "letner 4")
                      for v in (me.vertices[i] for i in p.vertices)])
    straps = np.array([me.vertices[i].co[:] for p in me.polygons if names[p.material_index] == "lether 2" for i in p.vertices])
    report = {
        "source": CREDIT, "native_units": {k: round(v, 4) for k, v in native.items()}, "scale": round(scale, 5),
        "size_m": {"height": round(float(np.ptp(co[:, 2])), 4), "width": round(float(np.ptp(co[:, 0])), 4),
                   "depth_with_boss_and_straps": round(float(np.ptp(co[:, 1])), 4)},
        "frame": {"z_m": [round(float(co[:, 2].min()), 4), round(float(co[:, 2].max()), 4)],
                  "board_y_m": [round(float(board[:, 1].min()), 4), round(float(board[:, 1].max()), 4)],
                  "boss_front_y_m": round(float(co[:, 1].max()), 4), "straps_back_y_m": round(float(straps[:, 1].min()), 4),
                  "pad_back_y_m": PAD_BACK},
        "materials": report_mats, "texture_px": TEXTURE_PX, "old_procedural": OLD,
        "at_57_37_px_per_m": {"height_px": round(HEIGHT * 57.37, 1), "width_px": round(float(np.ptp(co[:, 0])) * 57.37, 1)},
        "vertices": len(me.vertices), "faces": len(me.polygons), "uv_layers": [u.name for u in me.uv_layers]}
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{KEY}.blend"
    backup(path)
    blocks = {me, *me.materials, *(img for img in bpy.data.images if img.get("gear_model") == KEY)}
    bpy.data.libraries.write(str(path), blocks, fake_user=True, compress=True)
    js = OUT / f"{KEY}.json"
    backup(js)
    js.write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    print("## wrote", path)
    print("## report", json.dumps(report, ensure_ascii=False))


main()
