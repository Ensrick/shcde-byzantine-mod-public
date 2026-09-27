"""Render a downloaded model's mesh objects in three orthographic views (along world X, Y and Z) to
art/varangian/_scratch/gear_preview/<tag>_<view>_<engine>.png, read only (the .blend is never saved).

  pwsh -File art/varangian/gear/run_blender.ps1 -Blend <source.blend> -Script art/varangian/gear/preview_source.py \
       -Tag preview -ScriptArgs <tag>,<engine: WORKBENCH or CYCLES>
"""

import sys
from pathlib import Path

import bpy
from mathutils import Vector

OUT = Path(__file__).resolve().parents[1] / "_scratch" / "gear_preview"
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
TAG = ARGS[0] if ARGS else "model"
ENGINE = ARGS[1] if len(ARGS) > 1 else "WORKBENCH"
PX = 900


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    meshes = [o for o in scene.objects if o.type == "MESH" and o.name != "Plane" and not o.hide_render]
    for o in scene.objects:
        if o.type == "MESH" and o not in meshes:
            o.hide_render = True
    deps = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in meshes:
        ev = o.evaluated_get(deps)
        me = ev.to_mesh()
        pts += [o.matrix_world @ v.co for v in me.vertices]
        ev.to_mesh_clear()
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    centre, size = (lo + hi) / 2, hi - lo
    print("## evaluated box", tuple(round(v, 4) for v in lo), tuple(round(v, 4) for v in hi),
          "size", tuple(round(v, 4) for v in size))
    cam_data = bpy.data.cameras.new("Preview_Cam")
    cam_data.type = "ORTHO"
    cam = bpy.data.objects.new("Preview_Cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    r = scene.render
    r.resolution_x = r.resolution_y = PX
    r.resolution_percentage = 100
    r.film_transparent = False
    if ENGINE == "CYCLES":
        r.engine = "CYCLES"
        scene.cycles.samples = 48
        scene.cycles.use_denoising = False
        scene.cycles.device = "CPU"
        world = scene.world or bpy.data.worlds.new("Preview_World")
        scene.world = world
    else:
        r.engine = "BLENDER_WORKBENCH"
        sh = scene.display.shading
        sh.light = "STUDIO"
        sh.color_type = "TEXTURE"
        sh.show_cavity = True
        scene.display.render_aa = "8"
    scene.view_settings.view_transform = "Standard"
    span = max(size) * 1.1
    cam_data.ortho_scale = span
    views = {"alongY": (Vector((0, -1, 0)), Vector((0, 0, 1))), "alongX": (Vector((1, 0, 0)), Vector((0, 0, 1))),
             "alongZ": (Vector((0, 0, -1)), Vector((0, 1, 0))), "alongYneg": (Vector((0, 1, 0)), Vector((0, 0, 1)))}
    if len(ARGS) > 2:
        views = {k: v for k, v in views.items() if k in ARGS[2:]}
    for name, (look, up) in views.items():
        cam.matrix_world = look_at(centre - look * (span * 2), look, up)
        r.filepath = str(OUT / f"{TAG}_{name}_{ENGINE.lower()}.png")
        bpy.ops.render.render(write_still=True)
        print("## wrote", r.filepath, "px/m", round(PX / span, 1))


def look_at(pos, look, up):
    from mathutils import Matrix
    z = -look.normalized()
    x = up.cross(z).normalized()
    y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = pos
    return m


main()
