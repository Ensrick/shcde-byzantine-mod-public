"""Render both Sentinel jog actions at actual game scale, without saving source art."""
import math
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1] / 'tools')]
import core_common as c
import gear_kit as gk

scene = bpy.context.scene
scene.render.engine = 'BLENDER_WORKBENCH'
scene.render.film_transparent = False
scene.display.render_aa = '8'
sh = scene.display.shading
sh.light = 'STUDIO'
sh.color_type = 'TEXTURE'
sh.show_shadows = True
sh.show_cavity = False
sh.show_object_outline = False
sh.show_specular_highlight = True
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'
scene.world.color = (.25, .26, .28)
ground = bpy.data.objects.get('Ground')
if ground:
    ground.hide_render = True
c.gear_core(low=True)
sys.path.insert(0, str(HERE.parent / 'gear'))
import sentinel_gear
sentinel_gear.dress()

keys = (1, 5, 9, 13, 17, 21, 25, 29)
ppm = 57.37
ortho = 4.1
width = 2 * round(ortho * ppm / 2)
height = 2 * round(2.65 * ppm / 2)
size = (width, height)
outdir = HERE / 'review'
outdir.mkdir(exist_ok=True)

for facing in (1, 3):
    c.ROOT.rotation_euler.z = math.radians((3 - facing) * 45)
    cam = gk.game_camera(name=f'Sentinel_Jog_Game_{facing}')
    e = math.radians(30)
    gk.aim_camera(cam, (0, -.20, 1.10), (0, math.cos(e), -math.sin(e)), ortho)
    scene.camera = cam
    for label, action_name in (('before', 'Sentinel_Run_Original'), ('after', 'Sentinel_Run')):
        c.ac.play(c.RIG, bpy.data.actions[action_name])
        for frame in keys:
            scene.frame_set(frame)
            gk.render_png(cam, outdir / f'{label}_f{facing}_{frame:02d}.png', size)
        print('REVIEW', facing, label, keys)
