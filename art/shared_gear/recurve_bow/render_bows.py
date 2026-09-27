"""The bows side by side at real scale, each braced, seen from the side (the string plane): Sol's old Sentinel bow
(art/sentinel/Sentinel_Actions.blend, read only), the recurve bow's foot and cavalry variants, and the Border Rider's
current bow (art/border_rider/br_common.build_bow, only called: its files are not touched). Renders go to
art/shared_gear/_scratch/compare/ with a manifest; compose_bows.py (system Python) makes the review image.

  pwsh -File art/shared_gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend \
       -Script art/shared_gear/recurve_bow/render_bows.py -Tag render_bows
"""

import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ART / "border_rider"))
import recurve_bow as rb  # noqa: E402

OUT = HERE.parent / "_scratch" / "compare"
SOL_BOW = Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Translation((0.0, 0.10, 0.0))   # Sol's Sentinel bow mesh -> bow space
STRING = (0.85, 0.80, 0.68)
SPACING = 0.60
PPM = {"real": 300.0, "game": 57.37}


def material(name, rgb):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1.0)
    return m


def tube(points, radius, name, mat, sides=6):
    bm = bmesh.new()
    rings = []
    for i, p in enumerate(points):
        t = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
        a = t.cross(Vector((1.0, 0.0, 0.0))).normalized()
        b = t.cross(a)
        rings.append([bm.verts.new(p + (a * math.cos(2 * math.pi * k / sides) + b * math.sin(2 * math.pi * k / sides)) * radius)
                      for k in range(sides)])
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(sides):
            bm.faces.new((r0[k], r0[(k + 1) % sides], r1[(k + 1) % sides], r1[k]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def place(obj, k):
    obj.matrix_world = Matrix.Translation((0.0, -k * SPACING, 0.0)) @ obj.matrix_world
    return obj


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for o in bpy.context.scene.objects:
        o.hide_render = True
    string_mat = material("compare_string", STRING)
    bows = []
    # 1. Sol's old Sentinel bow and its braced string (its "Drawn" shape key at rest)
    old = bpy.data.objects.new("Compare_Old", bpy.data.objects["Sentinel_Bow"].data)
    s_old = bpy.data.objects.new("Compare_Old_String", bpy.data.objects["Sentinel_Bowstring"].data.copy())
    keys = s_old.data.shape_keys
    for o in (old, s_old):
        bpy.context.scene.collection.objects.link(o)
        o.matrix_world = SOL_BOW
    if keys:
        if keys.animation_data:
            keys.animation_data.action = None
        for kb in keys.key_blocks:
            kb.value = 0.0
    zs = [(SOL_BOW @ v.co).z for v in old.data.vertices]
    bows.append({"name": "Sol's Sentinel bow|(before)", "objects": [old, s_old], "length": max(zs) - min(zs), "brace": 0.21})
    # 2-3. the recurve bow, foot and cavalry, each strung at rest over its recurves
    for variant, title in (("foot", "Recurve bow, foot|(the Sentinel)"), ("cavalry", "Recurve bow, cavalry|(the Border Rider)")):
        o = bpy.data.objects.new(f"Compare_{variant}", rb.mesh("bow", variant))
        bpy.context.scene.collection.objects.link(o)
        s = tube(rb.rest_string(variant), 0.0045, f"Compare_{variant}_String", string_mat)
        d = rb.data()["variants"][variant]
        bows.append({"name": title, "objects": [o, s], "length": d["tip_to_tip_m"], "brace": d["brace_from_grip_centre_m"]})
    # 4. the Border Rider's current bow, built by its own code (nothing of Sol's is written)
    import br_common as br  # noqa: E402
    brb = br.build_bow(string=True)
    zs = [v.co.z for v in brb.data.vertices]
    bows.append({"name": "Border Rider's bow|now (Sol's)", "objects": [brb], "length": max(zs) - min(zs), "brace": 0.13})
    for k, b in enumerate(bows):
        for o in b["objects"]:
            o.hide_render = False
            place(o, k)
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    r = scene.render
    r.engine = "BLENDER_WORKBENCH"
    r.film_transparent = True
    scene.display.render_aa = "8"
    sh = scene.display.shading
    sh.light, sh.color_type = "STUDIO", "MATERIAL"
    sh.show_cavity = sh.show_shadows = sh.show_object_outline = sh.show_specular_highlight = False
    scene.view_settings.view_transform = "Standard"
    cam = bpy.data.objects.new("Compare_Cam", bpy.data.cameras.new("Compare_Cam"))
    cam.data.type = "ORTHO"
    scene.collection.objects.link(cam)
    scene.camera = cam
    # the side view: the camera looks along +X at the string plane, +Z up; the bows run right along -Y
    width_m = SPACING * len(bows) + 0.2
    height_m = 1.30
    centre = Vector((0.0, -SPACING * (len(bows) - 1) / 2, 0.0))
    cam.matrix_world = Matrix.Translation(centre + Vector((-5.0, 0.0, 0.0))) @ Vector((1.0, 0.0, 0.0)).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.data.ortho_scale = width_m
    cam.data.clip_end = 20.0
    manifest = {"bows": [{k: v for k, v in b.items() if k != "objects"} for b in bows], "spacing_m": SPACING,
                "width_m": width_m, "height_m": height_m, "views": {}}
    for view, ppm in PPM.items():
        r.resolution_x, r.resolution_y = int(round(width_m * ppm)), int(round(height_m * ppm))
        r.resolution_percentage = 100
        r.filepath = str(OUT / f"bows_{view}.png")
        bpy.ops.render.render(write_still=True)
        manifest["views"][view] = {"path": r.filepath, "px_per_m": ppm, "size": [r.resolution_x, r.resolution_y]}
        print("## wrote", r.filepath, r.resolution_x, "x", r.resolution_y)
    (OUT / "bows.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    for b in bows:
        print(f"## {b['name']}: {b['length']:.3f} m tip to tip, brace {b['brace']:.3f} m")


main()
