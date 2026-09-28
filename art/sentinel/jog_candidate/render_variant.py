"""Game-camera 40 Hz review for a separate Sentinel jog prototype.

Blender invocation: --python render_variant.py -- long|double
"""
import math
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1] / 'tools')]
import core_common as c
import gear_kit as gk

kind = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'double'
assert kind in ('current', 'long', 'double')
scene = bpy.context.scene
scene.render.engine = 'BLENDER_WORKBENCH'
scene.render.film_transparent = False
scene.display.render_aa = '8'
sh = scene.display.shading
sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_shadows = True
sh.show_cavity = False; sh.show_object_outline = False; sh.show_specular_highlight = True
scene.view_settings.view_transform = 'Standard'; scene.view_settings.look = 'None'
scene.world.color = (.25, .26, .28)
ground = bpy.data.objects.get('Ground')
if ground: ground.hide_render = True
c.gear_core(low=True)
sys.path.insert(0, str(HERE.parent / 'gear'))
import sentinel_gear
sentinel_gear.dress()

outdir = HERE / 'review' / kind
outdir.mkdir(parents=True, exist_ok=True)
ppm, ortho = 57.37, 4.1
size = (2 * round(ortho * ppm / 2), 2 * round(2.65 * ppm / 2))
for facing in (1, 3):
    c.ROOT.rotation_euler.z = math.radians((3 - facing) * 45)
    cam = gk.game_camera(name=f'Sentinel_{kind}_Game_{facing}')
    e = math.radians(30)
    gk.aim_camera(cam, (0, -.20, 1.10), (0, math.cos(e), -math.sin(e)), ortho)
    scene.camera = cam
    paths = {}
    c.ac.play(c.RIG, bpy.data.actions['Sentinel_Run'])
    for frame in range(1, 33):
        scene.frame_set(frame)
        path = outdir / f'f{facing}_{frame:02d}.png'
        gk.render_png(cam, path, size)
        paths[frame] = str(path)
    seq = bpy.data.scenes.new(f'Sentinel_{kind}_{facing}_Sequence')
    editor = seq.sequence_editor_create()
    tick = 1
    for _loop in range(2):
        for frame in range(1, 33):
            strip = editor.strips.new_image(f's{tick}', paths[frame], channel=1, frame_start=tick)
            strip.frame_final_duration = 2 if frame % 2 else 1
            tick += strip.frame_final_duration
    render = seq.render
    render.resolution_x, render.resolution_y, render.resolution_percentage = size[0], size[1], 100
    render.fps, render.fps_base = 40, 1.0
    render.use_sequencer, render.use_compositing = True, False
    render.image_settings.file_format = 'FFMPEG'
    render.ffmpeg.format, render.ffmpeg.codec = 'MPEG4', 'H264'
    render.ffmpeg.constant_rate_factor, render.ffmpeg.ffmpeg_preset = 'HIGH', 'GOOD'
    seq.frame_start, seq.frame_end = 1, tick - 1
    render.filepath = str(outdir / f'{kind}_f{facing}_40fps.mp4')
    bpy.ops.render.render(animation=True, scene=seq.name)
    bpy.data.scenes.remove(seq)
    print('REVIEW', kind, facing, len(paths), tick - 1)
