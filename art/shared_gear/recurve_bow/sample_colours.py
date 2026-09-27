"""The downloaded bow and arrow's apparent colours: render the model in Cycles under its own light (its node
materials: procedural wood, rope, feather and metal, and leather whose texture files are not in the download),
then take the median sRGB colour of each material's pixels (found by a flat Workbench render in which every
material has its own colour). Read only; the source .blend is never saved. prepare_bow.py's COLOURS come
from this script's output. Renders go to art/shared_gear/_scratch/gear_preview/.

  pwsh -File art/shared_gear/run_blender.ps1 -Blend art/shared_gear/recurve_bow/_source/Bow.blend \
       -Script art/shared_gear/recurve_bow/sample_colours.py -Tag sample_colours
"""

from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

OUT = Path(__file__).resolve().parents[1] / "_scratch" / "gear_preview"
# (name, look direction, image up, centre, width in m, height/width, objects): the bow's side (its lit face,
# along the source's -Z) and the arrow's side
VIEWS = [("bow", (0, 0, -1), (0, 1, 0), (0.0, 0.0, 0.0), 1.50, 0.25, ("Bow",)),
         ("grip", (0, 0, -1), (0, 1, 0), (0.0, -0.05, 0.0), 0.30, 0.5, ("Bow",)),
         ("arrow", (0, 0, -1), (0, 1, 0), (0.0, 0.0, 0.0), 0.75, 0.25, ("Arrow",))]
PX = 1600


def look_at(pos, look, up):
    z = -Vector(look).normalized()
    x = Vector(up).cross(z).normalized()
    y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = pos
    return m


def pixels(path):
    img = bpy.data.images.load(str(path))
    a = np.empty(img.size[0] * img.size[1] * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(-1, 4)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    cam = bpy.data.objects.new("Sample_Cam", bpy.data.cameras.new("Sample_Cam"))
    cam.data.type = "ORTHO"
    scene.collection.objects.link(cam)
    scene.camera = cam
    r = scene.render
    r.resolution_percentage = 100
    r.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    mats = sorted({m for o in scene.objects if o.type == "MESH" for m in o.data.materials if m}, key=lambda m: m.name)
    ids = {m.name: ((i * 37 % 255) / 255.0, (i * 91 % 255) / 255.0, (60 + i * 53 % 190) / 255.0)
           for i, m in enumerate(mats, 1)}
    saved = {m.name: tuple(m.diffuse_color) for m in mats}
    found = {}
    for name, look, up, centre, width, aspect, objs in VIEWS:
        for o in scene.objects:
            if o.type == "MESH":
                o.hide_render = o.name not in objs
        cam.data.ortho_scale = width
        cam.data.clip_end = 20.0
        cam.matrix_world = look_at(Vector(centre) - Vector(look).normalized() * 5.0, look, up)
        r.resolution_x, r.resolution_y = PX, int(PX * aspect)
        # the model's own look: Cycles, its node materials, its own area light and world
        r.engine = "CYCLES"
        scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.device = 64, False, "CPU"
        for m in mats:
            m.diffuse_color = saved[m.name]
        r.filepath = str(OUT / f"sample_{name}_cycles.png")
        bpy.ops.render.render(write_still=True)
        shade = pixels(r.filepath)
        # the material mask: flat, unshaded, no anti-aliasing
        r.engine = "BLENDER_WORKBENCH"
        sh = scene.display.shading
        sh.light, sh.color_type = "FLAT", "MATERIAL"
        sh.show_cavity = sh.show_shadows = sh.show_object_outline = sh.show_specular_highlight = False
        scene.display.render_aa = "OFF"
        for m in mats:
            m.diffuse_color = (*ids[m.name], 1.0)
        r.filepath = str(OUT / f"sample_{name}_ids.png")
        bpy.ops.render.render(write_still=True)
        mask = pixels(r.filepath)
        for m in mats:
            # the ID colour is a linear material colour, so the PNG stores its sRGB encoding
            lin = np.array(ids[m.name])
            srgb = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)
            hit = (np.abs(mask[:, :3] - srgb).max(axis=1) < 0.01) & (mask[:, 3] > 0.99) & (shade[:, 3] > 0.99)
            if hit.sum() < 20:
                continue
            med = np.median(shade[hit, :3], axis=0)
            found.setdefault(m.name, []).append((name, int(hit.sum()), [round(float(v), 3) for v in med]))
    for m in mats:
        m.diffuse_color = saved[m.name]
    for name, rows in found.items():
        print(f"## colour {name}: " + "; ".join(f"{v} {n} px median sRGB {c}" for v, n, c in rows))


main()
