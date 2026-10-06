"""Quick Workbench body-stage preview of the R86 walk (diagnostic only, not the production review).

Hides every cloth display (their keys belong to the R82 cut) and renders the last walk cycle from
front, left side, rear and the 30-degree game camera. Output: <scene dir>/body_preview/*.png
"""
import bpy, sys, math
from pathlib import Path
from mathutils import Vector
sc = bpy.context.scene
out = Path(bpy.data.filepath).parent / 'body_preview'; out.mkdir(exist_ok=True)
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
first = int(args[0]) if args else 145
count = int(args[1]) if len(args) > 1 else 8          # frames rendered
step = int(args[2]) if len(args) > 2 else 3
for o in bpy.data.objects:
    for m in o.modifiers:
        if m.type == 'CLOTH': m.show_viewport = False; m.show_render = False
cloth_like = ('IB_R85_Cape', 'IB_R84_Native_', 'IB_R84_Conforming', 'IB_R84_Pendant', 'IB_R45_Conforming', 'IB_R90_Death_Arrow_RB', 'IB_R90_Death_Melee_RB')
for o in bpy.data.objects:
    if o.name.startswith(cloth_like): o.hide_render = True
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_shadows = False
sc.render.resolution_x, sc.render.resolution_y = 360, 520; sc.render.film_transparent = False
cam_data = bpy.data.cameras.new('R86_preview'); cam = bpy.data.objects.new('R86_preview', cam_data); sc.collection.objects.link(cam)
cam_data.type = 'ORTHO'; cam_data.ortho_scale = 3.2; sc.camera = cam
views = {'front': (0, -1, 0), 'left': (1, 0, 0), 'rear': (0, 1, 0), 'game': (0.0, -math.cos(math.radians(30)), math.sin(math.radians(30)))}
target = Vector((0.15, 0.0, 1.25))
for f in range(first, first + count * step, step):
    sc.frame_set(f)
    for name, d in views.items():
        d = Vector(d).normalized(); cam.location = target + d * 8
        cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = str(out / f'{name}_f{f:03d}.png'); bpy.ops.render.render(write_still=True)
print('## preview', out)
