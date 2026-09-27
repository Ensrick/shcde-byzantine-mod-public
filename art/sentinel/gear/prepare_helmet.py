"""Sentinel gear, look 2: the author's helmet, "Helmet test" by Faolan (Sketchfab, CC BY 4.0; gear/NOTES.md), framed and
saved as one mesh with its steel, made from its own five maps, to art/sentinel/gear/_source/prepared/faolan_helmet.blend
with its measurements in faolan_helmet.json. Nothing written here is committed (the download stays out of git, as the
other downloaded models do); faolan_helmet.py fits it on his head at render time.

Run from the repository root, in an empty scene (the download's COLLADA is imported here, once per run):
  pwsh -File art/sentinel/gear/run_blender.ps1 -Script art/sentinel/gear/prepare_helmet.py -Tag prepare_helmet

The download (helmet-test.zip, extracted to gear/_source/helmet/) holds source/model.zip with model/model.dae and its
textures: a conical nasal helmet of 770 faces in a box 2.0 units tall, with one material (Material__26: albedo,
metallic, roughness, normal and ambient occlusion maps, 2048 px). Its parts: the bowl as two shells (outer and
inner), a brow band round the rim, and a nasal bar riveted up the front and hanging below the band.

- Frame (the model's units, kept): the inner rim's centre at the origin, the rim (the band's lower edge) at z = 0,
  +Z up to the point, -Y forward (the nasal), +X the wearer's left. faolan_helmet.py scales and places it.
- The steel: a Principled BSDF on the model's own maps, the albedo times the AO, the metallic, roughness and normal
  maps wired as they are; three nodes left neutral here ("tone" on the colour, "rough" a map range on the roughness,
  "metal" a factor on the metallic) take the metal standard's values at render time (faolan_helmet.STEEL). The
  images are packed into the prepared .blend. Workbench's viewport values: the albedo's median colour and the maps'
  means over the surface.
"""

import json
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix

GEAR = Path(__file__).resolve().parent
SRC = GEAR / "_source" / "helmet" / "source" / "model" / "model"
DAE = SRC / "model.dae"
MAPS = {"albedo": "sRGB", "AO": "Non-Color", "metallic": "Non-Color", "roughness": "Non-Color", "normal": "Non-Color"}
OUT = GEAR / "_source" / "prepared"
KEY = "faolan_helmet"
MESH = "Faolan_Helmet_Model"
SOURCE = {"title": "Helmet test", "author": "Faolan",
          "url": "https://sketchfab.com/3d-models/helmet-test-eb13368bf9d242bfa869ba8828b5ac8f",
          "designer": "https://sketchfab.com/Faolan", "licence": "CC BY 4.0",
          "licence_url": "http://creativecommons.org/licenses/by/4.0/", "file": "helmet-test.zip"}


def co(me):
    a = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", a)
    return a.reshape(-1, 3)


def islands(me):
    """The mesh's connected parts as vertex index lists, largest first."""
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    seen, parts = set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack, comp = [v], []
        seen.add(v.index)
        while stack:
            a = stack.pop()
            comp.append(a.index)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in seen:
                    seen.add(b.index)
                    stack.append(b)
        parts.append(comp)
    bm.free()
    return sorted(parts, key=len, reverse=True)


def colour(sockets, name):
    """A Mix node's colour socket `name` (the node has a float, a vector and a colour socket of each name)."""
    return next(s for s in sockets if s.name == name and s.type == "RGBA")


def steel_material(uv_name):
    """The model's material rebuilt on its own maps, the three render-time nodes neutral."""
    mat = bpy.data.materials.new("faolan_helmet_steel")
    mat.use_nodes = True
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    uv = nodes.new("ShaderNodeUVMap")
    uv.uv_map = uv_name
    tex = {}
    for i, (name, space) in enumerate(MAPS.items()):
        path = SRC / "textures" / f"Material _26_{name}.jpg"
        img = bpy.data.images.load(str(path), check_existing=False)
        img.name = f"faolan_helmet_{name.lower()}"
        img.colorspace_settings.name = space
        img.pack()
        img["gear_model"] = KEY
        n = nodes.new("ShaderNodeTexImage")
        n.name = n.label = name
        n.image = img
        n.location = (-900, 300 - 280 * i)
        links.new(uv.outputs["UV"], n.inputs["Vector"])
        tex[name] = n
    ao = nodes.new("ShaderNodeMix")
    ao.data_type, ao.blend_type, ao.name = "RGBA", "MULTIPLY", "ao"
    ao.inputs["Factor"].default_value = 1.0
    links.new(tex["albedo"].outputs["Color"], colour(ao.inputs, "A"))
    links.new(tex["AO"].outputs["Color"], colour(ao.inputs, "B"))
    tone = nodes.new("ShaderNodeMix")
    tone.data_type, tone.blend_type, tone.name = "RGBA", "MULTIPLY", "tone"
    tone.inputs["Factor"].default_value = 1.0
    colour(tone.inputs, "B").default_value = (1.0, 1.0, 1.0, 1.0)
    links.new(colour(ao.outputs, "Result"), colour(tone.inputs, "A"))
    links.new(colour(tone.outputs, "Result"), bsdf.inputs["Base Color"])
    metal = nodes.new("ShaderNodeMath")
    metal.operation, metal.name = "MULTIPLY", "metal"
    metal.inputs[1].default_value = 1.0
    links.new(tex["metallic"].outputs["Color"], metal.inputs[0])
    links.new(metal.outputs["Value"], bsdf.inputs["Metallic"])
    rough = nodes.new("ShaderNodeMapRange")
    rough.name = "rough"
    rough.inputs["To Min"].default_value, rough.inputs["To Max"].default_value = 0.0, 1.0
    links.new(tex["roughness"].outputs["Color"], rough.inputs["Value"])
    links.new(rough.outputs["Result"], bsdf.inputs["Roughness"])
    nmap = nodes.new("ShaderNodeNormalMap")
    nmap.uv_map = uv_name
    links.new(tex["normal"].outputs["Color"], nmap.inputs["Color"])
    links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    mat["gear_model"] = KEY
    nodes.active = tex["albedo"]                       # (what Workbench's texture colour shows)
    bad = [(lk.from_socket.name, lk.to_socket.name) for lk in links if not lk.is_valid or not lk.to_socket.enabled]
    assert not bad, f"links into hidden sockets: {bad}"
    return mat, {k: n.image for k, n in tex.items()}


def surface_means(me, images):
    """Each map's mean over the helmet's surface (texels at the faces' UV corners and centres, by face area) and the
    albedo's median, sRGB as stored."""
    uv = me.uv_layers.active.data
    samples, weights = [], []
    for p in me.polygons:
        pts = [uv[i].uv.copy() for i in p.loop_indices]
        centre = sum(pts, pts[0] * 0) / len(pts)
        for q in pts + [centre] * len(pts):
            samples.append((q.x % 1.0, q.y % 1.0))
            weights.append(p.area / (2 * len(pts)))
    samples, weights = np.array(samples), np.array(weights)
    out = {}
    for name, img in images.items():
        w, h = img.size
        px = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(px)
        px = px.reshape(h, w, 4)
        vals = px[np.clip((samples[:, 1] * h).astype(int), 0, h - 1), np.clip((samples[:, 0] * w).astype(int), 0, w - 1), :3]
        mean = (vals * weights[:, None]).sum(axis=0) / weights.sum()
        out[name] = {"mean": [round(float(v), 4) for v in mean]}
        if name == "albedo":
            out[name]["median"] = [round(float(v), 4) for v in np.median(vals, axis=0)]
    return out


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.wm.collada_import(filepath=str(DAE))
    obj = next(o for o in bpy.data.objects if o.type == "MESH")
    me = obj.data
    me.transform(obj.matrix_world)                     # (the COLLADA's Y-up turned to Z-up)
    parts = islands(me)
    P = co(me)
    outer, inner = parts[0], parts[1]                  # the two 140-vertex shells, the outer the wider
    if np.ptp(P[inner][:, 0]) > np.ptp(P[outer][:, 0]):
        outer, inner = inner, outer
    Pi = P[inner]
    rim = Pi[Pi[:, 2] < Pi[:, 2].min() + 0.01]
    centre = np.array([rim[:, 0].mean(), (rim[:, 1].min() + rim[:, 1].max()) / 2, rim[:, 2].mean()])
    me.transform(Matrix.Translation(tuple(-centre)))
    P = co(me)
    Pi, Po = P[inner], P[outer]
    ring = Pi[Pi[:, 2] < 0.01]
    oring = Po[Po[:, 2] < 0.01]
    # the band: the parts other than the shells at the rim, leaving out the nasal's strip up the front
    rest = np.ones(len(P), bool)
    rest[outer] = rest[inner] = False
    front = (np.abs(P[:, 0]) < 0.14) & (P[:, 1] < -0.55)
    band = P[rest & ~front & (P[:, 2] > -0.005) & (P[:, 2] < 0.4)]
    nasal = P[P[:, 2] < -0.01]
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    old_mats = list(me.materials)
    me.materials.clear()
    for m in old_mats:
        if m is not None and m.users == 0:
            bpy.data.materials.remove(m)
    mat, images = steel_material(me.uv_layers.active.name)
    me.materials.append(mat)
    me.name = MESH
    means = surface_means(me, images)
    med = means["albedo"]["median"]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in med]
    mat.diffuse_color = (*lin, 1.0)
    mat.metallic = means["metallic"]["mean"][0]
    mat.roughness = means["roughness"]["mean"][0]
    me["gear_model"] = KEY
    me["gear_part"] = "helmet"
    me["gear_source"] = f"{SOURCE['title']} by {SOURCE['author']}, {SOURCE['url']}"
    for img in bpy.data.images:
        if img.name.startswith("faolan_helmet_"):
            continue
        if img.users == 0:
            bpy.data.images.remove(img)
    report = {
        "key": KEY, "source": SOURCE, "blend": f"{KEY}.blend", "mesh": MESH, "faces": len(me.polygons),
        "vertices": len(me.vertices), "units": "the model's own (a box 2.0 units tall); faolan_helmet.py scales it",
        "frame": "the inner rim's centre at the origin, the rim at z = 0, +Z up to the point, -Y forward (the nasal), "
                 "+X the wearer's left",
        "source_rim_centre_units": [round(float(v), 4) for v in centre],
        "inner_rim": {"x": [round(float(ring[:, 0].min()), 4), round(float(ring[:, 0].max()), 4)],
                      "y": [round(float(ring[:, 1].min()), 4), round(float(ring[:, 1].max()), 4)]},
        "outer_rim": {"x": [round(float(oring[:, 0].min()), 4), round(float(oring[:, 0].max()), 4)],
                      "y": [round(float(oring[:, 1].min()), 4), round(float(oring[:, 1].max()), 4)]},
        "band": {"z": [round(float(band[:, 2].min()), 4), round(float(band[:, 2].max()), 4)],
                 "outer_x": round(float(np.abs(band[:, 0]).max()), 4)},
        "apex_z": round(float(P[:, 2].max()), 4), "inner_apex_z": round(float(Pi[:, 2].max()), 4),
        "nasal_below_rim": {"z": [round(float(nasal[:, 2].min()), 4), round(float(nasal[:, 2].max()), 4)],
                            "y": [round(float(nasal[:, 1].min()), 4), round(float(nasal[:, 1].max()), 4)],
                            "x": [round(float(nasal[:, 0].min()), 4), round(float(nasal[:, 0].max()), 4)]},
        "shells": {"outer_vertices": len(outer), "inner_vertices": len(inner)},
        "maps": {k: f"Material _26_{k}.jpg" for k in MAPS}, "map_means_srgb": means,
        "viewport": {"colour_linear": [round(v, 4) for v in lin], "metallic": round(mat.metallic, 4),
                     "roughness": round(mat.roughness, 4)},
    }
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{KEY}.blend"
    if path.exists():
        n = 1
        while path.with_name(f"{path.name}.bak.v{n}").exists():
            n += 1
        path.rename(path.with_name(f"{path.name}.bak.v{n}"))
    bpy.data.libraries.write(str(path), {me}, fake_user=True, compress=True)
    (OUT / f"{KEY}.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("## wrote", path)
    for k, v in report.items():
        print(f"## {k}: {json.dumps(v)}")


main()
