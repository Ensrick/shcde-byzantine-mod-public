"""The author's sword ("Magpie" by Tom McGrath, Sketchfab Free Standard licence) prepared as the Vanguard's
sword: one mesh in the old procedural sword's grip frame, its grip round where the fist closes, its base
colour texture, written to art/vanguard/gear/_source/prepared/magpie.blend with its measurements in
magpie.json (both git-ignored: the licence forbids redistributing the model; NOTES.md).

  - Size: the model's own, real-world scale (0.944 m from the pommel to the point).
  - Frame (build_vanguard.sword's): the origin on the grip's axis at the fist's centre, +Z to the point,
    +X along the cross-guard (the blade's width). The model's own origin is at the ring on its grip. The
    fist on the B3 grip spans 10.3 cm along it (measured on the thrust: the palm's heel 54 mm below its
    centre, the index finger 49 mm above), and the grip between the pommel's top (z -0.078 m) and the
    guard's arms (z +0.042 m) is 12.0 cm, so GRIP_CENTRE puts the fist's centre where it clears both by
    about 8 mm.
  - Grip: from the pommel's neck to the guard's centre block (GRIP_ENDS) the grip's oval section (23-34
    by 14-17 mm) is made round, GRIP_DIAMETER across, the size on which the B3 power grip passes
    art/tools/grip_enclosure.py, easing back to the model's own shape over RAMP at each end. The grip is
    first cut every CUT along its axis (its lower wrap is one band of faces), and each vertex keeps its
    angle round the axis, so the texture follows. The model's ring round the grip (a separate band, 37 by
    21 mm, under the fist's middle finger) is removed: made round with the grip it would lie inside it,
    facing inward.
  - Material: the base colour (2048 px) downscaled to 1024 px and packed; the metallic, roughness and
    normal maps are dropped (the Workbench sprite renderer shows colour only).

Run once after unzipping magpie.zip into art/vanguard/gear/_source/magpie/ (NOTES.md), from the
repository root (Blender 4.4, headless):
  blender --background -t 2 --factory-startup --python-exit-code 1 --python art/vanguard/gear/prepare_magpie.py
"""

import json
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "_source" / "magpie"
OUT = HERE / "_source" / "prepared"
KEY = "magpie"
CREDIT = {"title": "Magpie", "author": "Tom McGrath", "site": "Sketchfab",
          "url": "https://sketchfab.com/3d-models/magpie-bff50e86e527454bb9c6894b3c12c859",
          "profile": "https://sketchfab.com/TomMcGrath", "licence": "Sketchfab Free Standard",
          "file": "magpie.zip (source/Magpie.zip: Magpie.fbx; textures/Magpie_Base_Colour.png)"}
# the grip, measured on the model (z up its blade, origin at its ring): the pommel's neck narrows to 23 mm
# at z -0.078 m, the guard's centre block starts at z +0.030 m and its arms (wider than 38 mm) at +0.042 m;
# the fist reaches 54 mm below its centre and 49 mm above
GRIP_ENDS = (-0.078, 0.030)
FIST = (-0.054, 0.049)
GRIP_CENTRE = ((GRIP_ENDS[0] - FIST[0]) + (0.042 - FIST[1])) / 2.0      # -0.0155 m: the fist's centre
RING = (-0.004, 0.003)                                          # z range of the ring round the grip
RAMP = 0.006                                                    # m over which it eases back to the model
GRIP_DIAMETER = 0.031
CUT = 0.005                                                     # m between the cuts made along the grip
TEXTURE_PX = 1024
# the old procedural sword (build_vanguard.sword): pommel -0.19 m, grip to the guard at +0.105 m, the
# guard 0.26 m wide, the blade 0.15-0.80 m and 108 mm wide at its base, the grip 36 mm across its corners
OLD = {"length_m": 0.99, "pommel_z_m": -0.19, "guard_z_m": [0.105, 0.15], "guard_width_m": 0.26,
       "blade_m": 0.65, "blade_base_width_mm": 108.0, "grip_diameter_mm": 36.0}


def backup(path):
    if path.exists():
        n = 1
        while path.with_name(f"{path.name}.bak.v{n}").exists():
            n += 1
        path.rename(path.with_name(f"{path.name}.bak.v{n}"))


def section(co, edges, z):
    """The mesh's section at height z: points where edges cross it."""
    a, b = co[edges[:, 0]], co[edges[:, 1]]
    cross = ((a[:, 2] - z) * (b[:, 2] - z) <= 0) & (np.abs(a[:, 2] - b[:, 2]) > 1e-9)
    t = (z - a[cross, 2]) / (b[cross, 2] - a[cross, 2])
    return a[cross] + (b[cross] - a[cross]) * t[:, None]


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(SOURCE / "source" / "Magpie.fbx"))
    src = next(o for o in bpy.data.objects if o.type == "MESH")
    me = src.data.copy()
    me.transform(src.matrix_world)                              # z up the blade, x along the guard
    me.name = "Magpie_Sword_Model"
    co = np.array([v.co[:] for v in me.vertices])
    edges = np.array([e.vertices[:] for e in me.edges])
    native = {"length_m": round(float(co[:, 2].max() - co[:, 2].min()), 4),
              "pommel_end_z_m": round(float(co[:, 2].min()), 4), "point_z_m": round(float(co[:, 2].max()), 4),
              "guard_width_m": round(float(co[:, 0].max() - co[:, 0].min()), 4)}
    grip_before = []
    for z in np.arange(GRIP_ENDS[0], GRIP_ENDS[1] + 1e-6, 0.01):
        p = section(co, edges, z)
        grip_before.append([round(float(z - GRIP_CENTRE), 3), round(float(np.ptp(p[:, 0])) * 1000, 1),
                            round(float(np.ptp(p[:, 1])) * 1000, 1)])

    # the ring round the grip (its own loose part) removed, then the grip made round from end to end: its
    # lower wrap is one band of faces from the pommel's neck to the ring, so it is first cut every CUT
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    seen, ring = set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack, comp = [v], []
        seen.add(v.index)
        while stack:
            x = stack.pop()
            comp.append(x)
            for e in x.link_edges:
                o = e.other_vert(x)
                if o.index not in seen:
                    seen.add(o.index)
                    stack.append(o)
        if all(RING[0] <= p.co.z <= RING[1] for p in comp):
            ring += comp
    bmesh.ops.delete(bm, geom=ring, context="VERTS")
    cuts = 0
    for z in np.arange(GRIP_ENDS[0], GRIP_ENDS[1] + 1e-6, CUT):
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        cuts += len(bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=(0.0, 0.0, float(z)),
                                           plane_no=(0.0, 0.0, 1.0))["geom_cut"])
    bm.to_mesh(me)
    bm.free()
    moved = 0
    for v in me.vertices:
        if not GRIP_ENDS[0] <= v.co.z <= GRIP_ENDS[1]:
            continue
        w = min(1.0, (v.co.z - GRIP_ENDS[0]) / RAMP, (GRIP_ENDS[1] - v.co.z) / RAMP)
        r = (v.co.x ** 2 + v.co.y ** 2) ** 0.5
        if r < 1e-6:
            continue
        target = GRIP_DIAMETER / 2.0
        s = (r + (target - r) * w) / r
        v.co.x, v.co.y = v.co.x * s, v.co.y * s
        moved += 1
    me.transform(Matrix.Translation((0.0, 0.0, -GRIP_CENTRE)))    # origin at the fist's centre
    me.update()
    co = np.array([v.co[:] for v in me.vertices])
    edges = np.array([e.vertices[:] for e in me.edges])
    grip_after = []
    for z in np.arange(GRIP_ENDS[0] - GRIP_CENTRE, GRIP_ENDS[1] - GRIP_CENTRE + 1e-6, 0.01):
        p = section(co, edges, z)
        grip_after.append([round(float(z), 3), round(float(np.ptp(p[:, 0])) * 1000, 1),
                           round(float(np.ptp(p[:, 1])) * 1000, 1)])

    # the material: the base colour only, downscaled and packed
    img = bpy.data.images.load(str(SOURCE / "textures" / "Magpie_Base_Colour.png"))
    img.scale(TEXTURE_PX, TEXTURE_PX)
    img.name = "Magpie_Base_Colour"
    img.pack()
    img["gear_model"] = KEY
    mat = bpy.data.materials.new("Magpie_Sword")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = img
    mat.node_tree.links.new(tex.outputs["Color"], nodes["Principled BSDF"].inputs["Base Color"])
    nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.6
    nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.45
    nodes.active = tex
    mat.diffuse_color = (0.55, 0.57, 0.6, 1.0)
    mat["gear_model"] = KEY
    me.materials.clear()
    me.materials.append(mat)
    me["gear_model"] = KEY
    me["gear_source"] = f"{CREDIT['title']} by {CREDIT['author']} ({CREDIT['site']}, {CREDIT['licence']}), {CREDIT['url']}"

    zs = co[:, 2]
    blade = co[zs > 0.07 - GRIP_CENTRE]
    report = {
        "source": CREDIT, "native": native, "scale": 1.0,
        "frame": {"origin_from_model_origin_m": round(GRIP_CENTRE, 4), "grip_ends_m": [round(e - GRIP_CENTRE, 4) for e in GRIP_ENDS],
                  "pommel_end_z_m": round(float(zs.min()), 4), "point_z_m": round(float(zs.max()), 4),
                  "guard_z_m": [round(0.030 - GRIP_CENTRE, 4), round(0.075 - GRIP_CENTRE, 4)]},
        "grip": {"round_diameter_mm": GRIP_DIAMETER * 1000, "round_from_to_m": [round(e - GRIP_CENTRE, 4) for e in GRIP_ENDS],
                 "ramp_m": RAMP, "ring_vertices_removed": len(ring), "fist_from_to_m": list(FIST),
                 "cut_every_m": CUT, "cut_edges_added": cuts, "vertices_moved": moved,
                 "section_before_mm": grip_before, "section_after_mm": grip_after},
        "blade_base_width_mm": round(float(np.ptp(blade[blade[:, 2] < 0.12 - GRIP_CENTRE][:, 0])) * 1000, 1),
        "at_57_37_px_per_m": {"length_px": round(native["length_m"] * 57.37, 1),
                              "guard_px": round(native["guard_width_m"] * 57.37, 1)},
        "texture": {"base_colour_px": TEXTURE_PX, "dropped": ["Metallic", "Roughness", "Normal"]},
        "old_procedural": OLD, "vertices": len(me.vertices), "faces": len(me.polygons),
        "uv_layers": [uv.name for uv in me.uv_layers]}
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{KEY}.blend"
    backup(path)
    bpy.data.libraries.write(str(path), {me, mat, img}, fake_user=True, compress=True)
    js = OUT / f"{KEY}.json"
    backup(js)
    js.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("## wrote", path)
    print("## report", json.dumps(report))


main()
