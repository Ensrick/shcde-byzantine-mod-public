"""The Cataphract's long teardrop shield (the author, 2026-09-27: "it also had a long shield which I wanted for the
Ctaphract"; DESIGN.md): prepare the shield of sheffrator's "Medieval mace, shield and helmet." (Sketchfab, CC BY 4.0)
as cavalry prepared the set's helmet (b3/gear/prepare_helmet.py), and save it as one mesh to
art/cataphract/b3/gear/_source/prepared/shield.blend, with its measurements in shield.json beside it. Nothing written
here is committed: the model and everything made from it stay in the git-ignored gear/_source/.

Run once after a fresh download, from the repository root (one headless Blender at below-normal priority):
  blender --background -t 2 --factory-startup --python-exit-code 1 art/outfits/outfit_cataphract.blend \\
      --python art/cataphract/b3/cloak/prepare_shield.py
The outfit is only read (the steel of Sol's helmet); nothing saves it.

- Source: gear/_source/sheffrator/ (cavalry's copy of the zip in the author's Downloads, which is never touched):
  source/Homework15_01.fbx holds the mace, the shield and the helmet; textures/ShieldAO.png and ShieldNormal.png.
- Kept: the shield's pieces: the board (Main_Low), its boss, rim clips, arm pad and buckle (Diff_Low), its rivets
  (Rivets_Low.001) and its arm straps (Belts_Low). Dropped: the two long straps hanging loose down its back (the
  guige's ends) and the small keeper at one's end; they would swing into the rider's leg on a horse. The mace and
  the helmet are left out here.
- Frame: the model's, in metres, Z up (the point down), the face toward -Y (the FBX's centimetres and Y-up turned
  by the import); 1.00 m long and 0.49 m across as the model comes. cat_shield.py scales and fits it.
- Materials: the model has no colour map. Each colour below is multiplied by its ambient-occlusion map and baked
  into a colour texture, with its normal map kept:
  - the board's face: team colour, as the author asked for the Vanguard's kite shield ("Make sure the shield
    surface uses team color for the non metallic parts"): the neutral albedo 0.67 of the plume and the pennon,
    team_colour = 1 on the material, so the atlas's mask pass marks it red;
  - the boss, the rim clips, the buckle and the rivets: the steel of Sol's helmet, polished to the metal standard
    (metallic 0.9, roughness 0.3), Cycles taking the texture at half brightness as the helmet's steel does;
  - the board's back and edges, the straps and the arm pad: brown leather.
"""

import json
from pathlib import Path

import bmesh
import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
GEAR = HERE.parent / "gear"
SRC = GEAR / "_source" / "sheffrator"
OUT = GEAR / "_source" / "prepared"
FBX = SRC / "source" / "Homework15_01.fbx"
TEX = {"ao": SRC / "textures" / "ShieldAO.png", "normal": SRC / "textures" / "ShieldNormal.png"}
KEY = "sheffrator_shield"
SOURCE = {"title": "Medieval mace, shield and helmet.", "author": "sheffrator", "licence": "CC BY 4.0",
          "url": "https://sketchfab.com/3d-models/medieval-mace-shield-and-helmet-c7edeed324fa46c6b9997bbec36e2b03",
          "profile": "https://sketchfab.com/sheffrator", "file": "medieval-mace-shield-and-helmet(1).zip"}
PIECES = ("Main_Low", "Diff_Low", "Rivets_Low.001", "Belts_Low")
STEEL = {"base": (0.35, 0.40, 0.45), "metallic": 0.88, "roughness": 0.26}    # Sol_Cataphract_Helmet's, if absent
SHINE = {"metallic": 0.9, "roughness": 0.3}           # the metal standard (helmets, 2026-09-27)
STEEL_TONE = 0.5                                      # Cycles' steel at half the texture's brightness (the helmet's)
TEAM_BASE = 0.67                                      # the neutral albedo of the plume and the pennon (cat_common)
TEAM_ROUGHNESS = 0.6                                  # a painted face
LEATHER = {"base": (0.25, 0.15, 0.08), "roughness": 0.8}
FRONT = 0.2                                           # a board face whose normal points this far to -Y is its face
PAD_MIN = 70                                          # the arm pad: the Diff_Low island on the back of this size or more
LONG_STRAP = 0.5                                      # m: a strap island this long is a loose end of the guige
KEEPER_MAX = 16                                       # a strap island this small at a long strap's end is its keeper
TEXTURE_PX = 1024
SLOTS = ("team", "steel", "leather")


def co_of(me):
    a = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", a)
    return a.reshape(-1, 3)


def islands(bm_):
    """The mesh's connected pieces, as lists of vertices."""
    seen, out = set(), []
    for v0 in bm_.verts:
        if v0.index in seen:
            continue
        stack, comp = [v0], []
        seen.add(v0.index)
        while stack:
            v = stack.pop()
            comp.append(v)
            for e in v.link_edges:
                w = e.other_vert(v)
                if w.index not in seen:
                    seen.add(w.index)
                    stack.append(w)
        out.append(comp)
    return out


def sol_steel():
    """The steel of Sol's helmet (the outfit, only read), or STEEL."""
    mat = bpy.data.materials.get("Sol_Cataphract_Helmet")
    bsdf = mat.node_tree.nodes.get("Principled BSDF") if mat and mat.use_nodes else None
    if bsdf is None:
        return dict(STEEL, source="STEEL")
    return {"base": tuple(round(v, 4) for v in bsdf.inputs["Base Color"].default_value[:3]),
            "metallic": round(bsdf.inputs["Metallic"].default_value, 3),
            "roughness": round(bsdf.inputs["Roughness"].default_value, 3), "source": mat.name}


def linear_to_srgb(c):
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * np.power(c, 1 / 2.4) - 0.055)


def texture(name, px, colorspace):
    """Save a TEXTURE_PX RGBA float image (bottom row first, as Blender stores it) as PNG in prepared/ and pack it."""
    out = OUT / f"{KEY}_{name}_{TEXTURE_PX}.png"
    img = bpy.data.images.new(f"{KEY}_{name}_{TEXTURE_PX}", TEXTURE_PX, TEXTURE_PX, alpha=True)
    img.colorspace_settings.name = colorspace
    img.pixels.foreach_set(px.astype(np.float32).reshape(-1))
    img.filepath_raw, img.file_format = str(out), "PNG"
    img.save()
    bpy.data.images.remove(img)
    tex = bpy.data.images.load(str(out))
    tex.name = f"{KEY}_{name}_{TEXTURE_PX}"
    tex.colorspace_settings.name = colorspace
    tex.pack()
    tex["gear_model"] = KEY
    return tex


def load_pixels(path):
    img = bpy.data.images.load(str(path))
    img.colorspace_settings.name = "Non-Color"
    size = tuple(img.size)
    if size != (TEXTURE_PX, TEXTURE_PX):
        img.scale(TEXTURE_PX, TEXTURE_PX)
    px = np.empty(TEXTURE_PX * TEXTURE_PX * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(-1, 4), size


def material(name, t_base, t_norm, metallic, roughness, mean_rgb, tone=None, tint=False):
    """A Principled material on a baked colour texture and the normal map; `tone` multiplies Cycles' base colour;
    `tint` puts a multiply node before the base colour (named "tint", white: the reviews' team colour)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    n_base = nodes.new("ShaderNodeTexImage")
    n_base.image = t_base
    n_norm = nodes.new("ShaderNodeTexImage")
    n_norm.image = t_norm
    n_map = nodes.new("ShaderNodeNormalMap")
    n_map.uv_map = "UVMap"
    out = n_base.outputs["Color"]
    for label, value in (("tone", tone), ("tint", 1.0 if tint else None)):
        if value is None:
            continue
        mix = nodes.new("ShaderNodeMix")
        mix.name = mix.label = label
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs[7].default_value = (value, value, value, 1.0)
        links.new(out, mix.inputs[6])
        out = mix.outputs[2]
    links.new(out, bsdf.inputs["Base Color"])
    links.new(n_norm.outputs["Color"], n_map.inputs["Color"])
    links.new(n_map.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    nodes.active = n_base                                 # Workbench's texture colour shows the active image
    mat.diffuse_color = (*mean_rgb, 1.0)
    mat.metallic, mat.roughness = metallic, roughness
    mat["gear_model"] = KEY
    return mat


def materials(steel):
    ao, ao_size = load_pixels(TEX["ao"])
    nrm, nrm_size = load_pixels(TEX["normal"])
    occ = ao[:, :3].mean(axis=1, keepdims=True)           # grey: 1 open, 0 fully occluded
    t_norm = texture("normal", nrm, "Non-Color")
    out = {}
    for slot, rgb in (("team", (TEAM_BASE,) * 3), ("steel", steel["base"]), ("leather", LEATHER["base"])):
        base = np.hstack([linear_to_srgb(np.array(rgb)[None, :] * occ), np.ones((len(occ), 1))])
        t_base = texture(slot, base, "sRGB")
        mean = [float(v) for v in (np.array(rgb) * float(occ.mean()))]
        if slot == "team":
            mat = material("Cataphract_Shield_Team", t_base, t_norm, 0.0, TEAM_ROUGHNESS, mean, tint=True)
            mat["team_colour"] = 1.0                        # for the atlas's mask pass: this material is team colour
        elif slot == "steel":
            mat = material("Cataphract_Shield_Steel", t_base, t_norm, SHINE["metallic"], SHINE["roughness"], mean,
                           tone=STEEL_TONE)
        else:
            mat = material("Cataphract_Shield_Leather", t_base, t_norm, 0.0, LEATHER["roughness"], mean)
        out[slot] = mat
    files = sorted(f"{KEY}_{name}_{TEXTURE_PX}.png" for name in ("normal",) + SLOTS)
    return out, {"ao_px": list(ao_size), "normal_px": list(nrm_size), "ao_mean": round(float(occ.mean()), 4),
                 "files": files}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    steel = sol_steel()
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(FBX))
    new = {o.name: o for o in bpy.data.objects if o not in before}
    bpy.context.view_layer.update()
    report = {"key": KEY, "source": SOURCE, "steel": steel, "shine": SHINE, "cycles_tone": STEEL_TONE,
              "team_base": TEAM_BASE, "leather": LEATHER, "pieces": {}}
    bm_ = bmesh.new()
    slot_layer = bm_.faces.layers.int.new("slot")
    piece_layer = bm_.faces.layers.int.new("piece")
    for k, name in enumerate(PIECES):
        o = new[name]
        me = o.data.copy()
        me.transform(o.matrix_world)                    # centimetres, Y up -> metres, Z up (the import's turn)
        pbm = bmesh.new()
        pbm.from_mesh(me)
        pbm.normal_update()
        slots = {}
        if name == "Main_Low":
            for f in pbm.faces:
                slots[f.index] = "team" if -f.normal.y > FRONT else "leather"
        elif name == "Diff_Low":
            pad = None
            for comp in islands(pbm):
                ys = np.array([v.co.y for v in comp])
                kind = "leather" if len(comp) >= PAD_MIN and ys.mean() > -0.01 else "steel"
                pad = comp if kind == "leather" else pad
                for v in comp:
                    for f in v.link_faces:
                        slots[f.index] = kind
            if pad is not None:
                pc = np.array([list(v.co) for v in pad])
                report["arm_pad"] = {"centre": np.round(pc.mean(axis=0), 4).tolist(),
                                     "lo": np.round(pc.min(axis=0), 4).tolist(), "hi": np.round(pc.max(axis=0), 4).tolist()}
        elif name == "Rivets_Low.001":
            slots = {f.index: "steel" for f in pbm.faces}
        else:
            # the straps: the two long ones hanging loose down the back (the guige's ends) go, with the small
            # keeper at a long strap's end; they swing into his leg on a horse. The arm straps (the enarmes) stay.
            comps = [(comp, np.array([list(v.co) for v in comp])) for comp in islands(pbm)]
            long_ = [(c, co) for c, co in comps if np.ptp(co[:, 2]) > LONG_STRAP]
            near = lambda co: any((co.min(axis=0) > lc.min(axis=0) - 0.01).all()        # noqa: E731
                                  and (co.max(axis=0) < lc.max(axis=0) + 0.01).all() for _c, lc in long_)
            gone = long_ + [(c, co) for c, co in comps if len(c) < KEEPER_MAX and near(co)]
            report["dropped_straps"] = [{"vertices": len(c), "lo": np.round(co.min(axis=0), 4).tolist(),
                                         "hi": np.round(co.max(axis=0), 4).tolist()} for c, co in gone]
            for c, _co in gone:
                bmesh.ops.delete(pbm, geom=c, context="VERTS")
            pbm.faces.index_update()
            slots = {f.index: "leather" for f in pbm.faces}
        pbm.to_mesh(me)
        pbm.free()
        co = co_of(me)
        count = {s: sum(1 for v in slots.values() if v == s) for s in SLOTS}
        report["pieces"][name] = {"vertices": len(me.vertices), "faces": len(me.polygons), "slots": count,
                                  "lo": np.round(co.min(axis=0), 4).tolist(), "hi": np.round(co.max(axis=0), 4).tolist()}
        n0 = len(bm_.faces)
        bm_.from_mesh(me)
        bm_.faces.ensure_lookup_table()
        for i, f in enumerate(bm_.faces[n0:]):
            f[slot_layer] = SLOTS.index(slots[i])
            f[piece_layer] = k
        bpy.data.meshes.remove(me)
    shield = bpy.data.meshes.new(f"Cataphract_Gear_{KEY}")
    bm_.to_mesh(shield)
    bm_.free()
    shield.uv_layers[0].name = "UVMap"
    mats, tex_info = materials(steel)
    for slot in SLOTS:
        shield.materials.append(mats[slot])
    slot_of = [0] * len(shield.polygons)
    shield.attributes["slot"].data.foreach_get("value", slot_of)
    for p in shield.polygons:
        p.material_index = slot_of[p.index]
        p.use_smooth = True
    # the board's outline in its plane (x across, z along), for the cloak's collider: the convex hull of the board
    board = co_of(shield)[[v for p in shield.polygons if shield.attributes["piece"].data[p.index].value == 0
                           for v in p.vertices]]
    pts = board[:, [0, 2]]
    hull = _hull(pts)
    co = co_of(shield)
    report["board"] = {"lo": np.round(board.min(axis=0), 4).tolist(), "hi": np.round(board.max(axis=0), 4).tolist(),
                       "outline_xz": np.round(hull, 4).tolist(), "point": np.round(board[np.argmin(board[:, 2])], 4).tolist(),
                       "top_z": round(float(board[:, 2].max()), 4)}
    shield["gear_model"] = KEY
    shield["gear_source"] = f"{SOURCE['title']} by {SOURCE['author']}, {SOURCE['url']} ({SOURCE['licence']})"
    for name in list(new):                               # the imported objects go; nothing is saved but the mesh
        bpy.data.objects.remove(new[name])
    path = OUT / "shield.blend"
    if path.exists():
        n = 1
        while path.with_name(f"{path.name}.bak.v{n}").exists():
            n += 1
        path.rename(path.with_name(f"{path.name}.bak.v{n}"))
    bpy.data.libraries.write(str(path), {shield}, fake_user=True, compress=True)
    report.update({"mesh": {"pieces": list(PIECES), "materials": [mats[s].name for s in SLOTS],
                            "vertices": len(shield.vertices), "faces": len(shield.polygons),
                            "triangles": sum(len(p.vertices) - 2 for p in shield.polygons),
                            "faces_per_material": {s: sum(1 for v in slot_of if v == i) for i, s in enumerate(SLOTS)},
                            "lo": np.round(co.min(axis=0), 4).tolist(), "hi": np.round(co.max(axis=0), 4).tolist()},
                   "textures": dict(tex_info, px=TEXTURE_PX)})
    (OUT / "shield.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("## wrote", path)
    for k, v in report.items():
        print(f"## {k}: {json.dumps(v)}")


def _hull(p):
    """The convex hull of 2D points, counter-clockwise (Andrew's monotone chain)."""
    p = sorted(set(map(tuple, np.round(p, 6))))

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for q in p:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], q) <= 0:
            lower.pop()
        lower.append(q)
    for q in reversed(p):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], q) <= 0:
            upper.pop()
        upper.append(q)
    return np.array(lower[:-1] + upper[:-1])


main()
