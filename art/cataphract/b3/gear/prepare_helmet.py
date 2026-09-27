"""Cataphract B3 gear: prepare the helmet of sheffrator's "Medieval mace, shield and helmet." (Sketchfab, CC BY 4.0)
for cat_common.build_helmet, and save it as one mesh to art/cataphract/b3/gear/_source/prepared/helmet.blend, with its
measurements in helmet.json beside it. Nothing written here is committed (gear/NOTES.md).

Run once after a fresh download, from the repository root (one headless Blender at below-normal priority):
  pwsh -File art/horse/blender.ps1 art/outfits/outfit_cataphract.blend art/cataphract/b3/gear/prepare_helmet.py prepare_helmet
The outfit is only read (the steel of Sol's helmet); nothing saves it.

- Source: gear/_source/sheffrator/ (a copy of the zip in the author's Downloads, which is never touched):
  source/Homework15_01.fbx holds the mace, the shield and the helmet; textures/HelmetAO.png and HelmetNormal.png.
- Kept: the helmet's pieces (the bowl, the face mask on its hinge, the scale aventail, the finial and the brow's
  ornament, the rivets). Dropped: the mace, the shield, and the sculpted horse-tail that curves from the finial
  down the back to the aventail's hem (an island of the mask's mesh): the Cataphract's own team-colour plume
  hangs from the finial in its place, with physics (cat_common.Plume).
- Frame: the model's, in metres, Z up, the mask toward -Y (the FBX's centimetres and Y-up turned by the import).
  cat_common.HELMET fits it to the rider's head.
- Material: the model has no colour map. Its base colour is the steel of Sol's helmet (Sol_Cataphract_Helmet)
  times its ambient-occlusion map, baked into a colour texture, with its normal map; polished steel, metallic
  0.9 and roughness 0.3 (SHINE), on the node and in the viewport values; the aventail's scales on a copy,
  roughness 0.5 (SCALES). Cycles takes the texture times STEEL_TONE, so the highlights stay glints at the
  game's scale; Workbench shows the colour texture itself (the active image).
"""

import json
from pathlib import Path

import bmesh
import bpy
import numpy as np

GEAR = Path(__file__).resolve().parent
SRC = GEAR / "_source" / "sheffrator"
OUT = GEAR / "_source" / "prepared"
FBX = SRC / "source" / "Homework15_01.fbx"
TEX = {"ao": SRC / "textures" / "HelmetAO.png", "normal": SRC / "textures" / "HelmetNormal.png"}
KEY = "sheffrator_helmet"
SOURCE = {"title": "Medieval mace, shield and helmet.", "author": "sheffrator", "licence": "CC BY 4.0",
          "url": "https://sketchfab.com/3d-models/medieval-mace-shield-and-helmet-c7edeed324fa46c6b9997bbec36e2b03",
          "profile": "https://sketchfab.com/sheffrator", "file": "medieval-mace-shield-and-helmet(1).zip"}
PIECES = ("MainCone_Low", "Mask_Low", "Aventail_Low", "Details_Low", "Rivets_Low", "Axis_Low")
TAIL = ("Mask_Low", 0.34)          # the island of this piece reaching above this height (m) is the horse-tail
STEEL = {"base": (0.35, 0.40, 0.45), "metallic": 0.88, "roughness": 0.26}    # Sol_Cataphract_Helmet's, if absent
# polished steel (the author, 2026-09-27: "All the troops helmets should look metallic, I see we haven't got them all
# with that steel shien"): on the node (Cycles, the atlas) and in the viewport values (Workbench, the reviews)
SHINE = {"metallic": 0.9, "roughness": 0.3}
# the aventail's scales on their own copy of the steel, a little rougher: at 0.3 their rows mirrored the key light
# as a streak down the back (clusters of 13 blown pixels at the game's scale, facing 7)
SCALES = {"metallic": 0.9, "roughness": 0.5}
# Cycles' base colour is the baked steel times this tone, so the key light's reflection stays a glint at the
# game's 57.37 px/m (the helmet's pixels at 250 or more, family A at walk 0 and gallop 8, facings 1, 3, 5, 7, the
# sprite rig's light: at tone 1.0 119 over the walk's four facings alone; at 0.5, with the scales at 0.5, 20 over all
# eight, in clusters of 4 pixels at most); Workbench shows the baked texture itself
STEEL_TONE = 0.5
TEXTURE_PX = 1024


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


def steel_material(steel):
    """Sol's helmet steel times the model's ambient occlusion (a colour texture), its normal map, Sol's shine."""
    ao, ao_size = load_pixels(TEX["ao"])
    nrm, nrm_size = load_pixels(TEX["normal"])
    occ = ao[:, :3].mean(axis=1, keepdims=True)                       # grey: 1 open, 0 fully occluded
    base = np.hstack([linear_to_srgb(np.array(steel["base"])[None, :] * occ), np.ones((len(occ), 1))])
    t_base = texture("basecolor", base, "sRGB")
    t_norm = texture("normal", nrm, "Non-Color")
    mat = bpy.data.materials.new("Cataphract_Helmet_Steel")
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    n_base = nodes.new("ShaderNodeTexImage")
    n_base.image = t_base
    n_norm = nodes.new("ShaderNodeTexImage")
    n_norm.image = t_norm
    n_map = nodes.new("ShaderNodeNormalMap")
    n_map.uv_map = "UVMap"
    tone = nodes.new("ShaderNodeMix")
    tone.data_type, tone.blend_type = "RGBA", "MULTIPLY"
    tone.inputs["Factor"].default_value = 1.0
    tone.inputs[7].default_value = (STEEL_TONE, STEEL_TONE, STEEL_TONE, 1.0)
    links.new(n_base.outputs["Color"], tone.inputs[6])
    links.new(tone.outputs[2], bsdf.inputs["Base Color"])
    links.new(n_norm.outputs["Color"], n_map.inputs["Color"])
    links.new(n_map.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Metallic"].default_value = SHINE["metallic"]
    bsdf.inputs["Roughness"].default_value = SHINE["roughness"]
    nodes.active = n_base                               # Workbench's texture colour shows the active image
    mean = [float(v) for v in (np.array(steel["base"]) * float(occ.mean()))]
    mat.diffuse_color = (*mean, 1.0)
    mat.metallic, mat.roughness = SHINE["metallic"], SHINE["roughness"]
    mat["gear_model"] = KEY
    scales = mat.copy()                                 # the aventail's scales: the same steel, rougher
    scales.name = "Cataphract_Helmet_Scales"
    scales.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = SCALES["roughness"]
    scales.metallic, scales.roughness = SCALES["metallic"], SCALES["roughness"]
    scales["gear_model"] = KEY
    return (mat, scales), {"ao_px": list(ao_size), "normal_px": list(nrm_size), "ao_mean": round(float(occ.mean()), 4)}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    steel = sol_steel()
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(FBX))
    new = {o.name: o for o in bpy.data.objects if o not in before}
    bpy.context.view_layer.update()
    report = {"key": KEY, "source": SOURCE, "steel": steel, "shine": SHINE, "scales": SCALES, "cycles_tone": STEEL_TONE,
              "pieces": {}}
    parts = []
    for name in PIECES:
        o = new[name]
        me = o.data.copy()
        me.transform(o.matrix_world)                    # centimetres, Y up -> metres, Z up (the import's turn)
        bm_ = bmesh.new()
        bm_.from_mesh(me)
        dropped = []
        if name == TAIL[0]:
            for comp in islands(bm_):
                z = np.array([v.co.z for v in comp])
                if z.max() > TAIL[1]:
                    co = np.array([list(v.co) for v in comp])
                    dropped.append({"vertices": len(comp), "lo": np.round(co.min(axis=0), 4).tolist(),
                                    "hi": np.round(co.max(axis=0), 4).tolist()})
                    bmesh.ops.delete(bm_, geom=comp, context="VERTS")
        bm_.to_mesh(me)
        bm_.free()
        co = co_of(me)
        report["pieces"][name] = {"vertices": len(me.vertices), "triangles": sum(len(p.vertices) - 2 for p in me.polygons),
                                  "lo": np.round(co.min(axis=0), 4).tolist(), "hi": np.round(co.max(axis=0), 4).tolist()}
        if dropped:
            report["pieces"][name]["dropped_horse_tail"] = dropped
        parts.append(me)
    # the socket: the finial's top (Details_Low above the bowl), where the horse-tail went in
    fin = co_of(parts[PIECES.index("Details_Low")])
    top = fin[fin[:, 2] > fin[:, 2].max() - 0.012]
    socket = [round(float(top[:, 0].mean()), 4), round(float(top[:, 1].mean()), 4), round(float(fin[:, 2].max()), 4)]
    report["socket"] = socket
    # one mesh; each face keeps its piece (the "piece" face attribute: the index in PIECES)
    bm_ = bmesh.new()
    for k, me in enumerate(parts):
        n0 = len(bm_.faces)
        bm_.from_mesh(me)
        layer = bm_.faces.layers.int.get("piece") or bm_.faces.layers.int.new("piece")
        bm_.faces.ensure_lookup_table()
        for f in bm_.faces[n0:]:
            f[layer] = k
        bpy.data.meshes.remove(me)
    helmet = bpy.data.meshes.new(f"Cataphract_Gear_{KEY}")
    bm_.to_mesh(helmet)
    bm_.free()
    helmet.uv_layers[0].name = "UVMap"
    mats, tex_info = steel_material(steel)
    for mat in mats:
        helmet.materials.append(mat)
    piece = [0] * len(helmet.polygons)
    helmet.attributes["piece"].data.foreach_get("value", piece)
    k_av = PIECES.index("Aventail_Low")
    for p in helmet.polygons:
        p.material_index = 1 if piece[p.index] == k_av else 0
        p.use_smooth = True
    co = co_of(helmet)
    helmet["gear_model"] = KEY
    helmet["gear_source"] = f"{SOURCE['title']} by {SOURCE['author']}, {SOURCE['url']} ({SOURCE['licence']})"
    helmet["socket"] = socket
    for name in list(new):                               # the imported objects go; nothing is saved but the mesh
        bpy.data.objects.remove(new[name])
    path = OUT / "helmet.blend"
    if path.exists():
        n = 1
        while path.with_name(f"{path.name}.bak.v{n}").exists():
            n += 1
        path.rename(path.with_name(f"{path.name}.bak.v{n}"))
    bpy.data.libraries.write(str(path), {helmet}, fake_user=True, compress=True)
    report.update({"mesh": {"pieces": list(PIECES), "vertices": len(helmet.vertices), "faces": len(helmet.polygons),
                            "triangles": sum(len(p.vertices) - 2 for p in helmet.polygons),
                            "lo": np.round(co.min(axis=0), 4).tolist(), "hi": np.round(co.max(axis=0), 4).tolist()},
                   "textures": dict(tex_info, px=TEXTURE_PX)})
    (OUT / "helmet.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("## wrote", path)
    for k, v in report.items():
        print(f"## {k}: {json.dumps(v)}")


main()
