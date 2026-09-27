"""Archer celebrate sheet frames and exact 155-entry 40 Hz carrier movie."""
import json
import math
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
ART = HERE.parent
sys.path[:0] = [str(ART / 'tools'), str(ART / 'outfits')]
import anim_cookbook as ac
import gear_kit as gk
from outfit_common import backup

scene = bpy.context.scene
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
root = bpy.data.objects['Shared_Humanoid_Height']
bow = bpy.data.objects['Sentinel_Bow_Celebrate']
string = bpy.data.objects['Sentinel_Bowstring_Celebrate']
ac.play(rig, bpy.data.actions['Sentinel_Celebrate'])
ac.play(bow, bpy.data.actions['Sentinel_Bow_Celebrate_Path'])
scene.render.engine = 'BLENDER_WORKBENCH'
scene.render.film_transparent = False
scene.display.render_aa = '8'
shade = scene.display.shading
shade.light, shade.color_type = 'STUDIO', 'TEXTURE'
shade.show_shadows = True
shade.show_cavity = False
shade.show_object_outline = False
shade.show_specular_highlight = True
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'
scene.world.color = (.25, .26, .28)
ground = bpy.data.objects.get('Ground')
if ground:
    ground.hide_render = True
for name in ('Sentinel_Bow', 'Sentinel_Bowstring', 'Sentinel_Arrow',
             'Sentinel_Bow_Carry', 'Sentinel_Bowstring_Carry',
             'Sentinel_Bow_Low_Carry', 'Sentinel_Bowstring_Low_Carry',
             'Sentinel_Shield_Held', 'Sentinel_Shield_Held_Melee',
             'Sentinel_Hand_Axe'):
    obj = bpy.data.objects.get(name)
    if obj:
        obj.hide_render = True
bow.hide_render = string.hide_render = False
bpy.data.objects['Sentinel_Shield_Back'].hide_render = False
bpy.data.objects['Sentinel_Hip_Quiver'].hide_render = False
sys.path.insert(0, str(HERE / 'gear'))
import sentinel_gear as sg  # noqa: E402  (the author's bow, arrows, axe and the helmet's steel; render-time only)
sg.dress()

review = HERE / 'review'
work = HERE / '_work' / 'celebrate'
review.mkdir(exist_ok=True)
work.mkdir(parents=True, exist_ok=True)
table = json.loads((HERE / 'celebrate_table.json').read_text('utf8'))
assert len(table['phases']) == 155 and set(table['phases']) == set(range(1, 13))


def camera(view, ortho, ppm):
    root.rotation_euler.z = math.radians(90 if view == 'g1' else 0)
    if view == '3q':
        cam = gk.three_quarter_camera(name='Sentinel_Celebrate_3Q')
        gk.aim_camera(cam, (0, -.18, 1.10), (2.7, 5.0, -.85), ortho)
    else:
        cam = gk.game_camera(name='Sentinel_Celebrate_Game')
        e = math.radians(30)
        gk.aim_camera(cam, (0, -.18, 1.10), (0, math.cos(e), -math.sin(e)), ortho)
    size = (2 * round(ortho * ppm / 2), 2 * round(3.0 * ppm / 2))
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = size
    return cam, size


keys = [1, 3, 5, 7, 9, 12]
labels = ['guard', 'bow rising', 'body lifts', 'bow high', 'stretch', 'apex']
views = {'3q': {}, 'g1': {}, 'g3': {}}
cam, size = camera('3q', 3.9, 145.0)
paths = {}
for phase in range(1, 13):
    scene.frame_set(phase)
    path = work / f'3q_{phase:02d}.png'
    backup(path)
    gk.render_png(cam, path, size)
    paths[phase] = str(path)
    if phase in keys:
        views['3q'][str(phase)] = str(path)
for view in ('g1', 'g3'):
    cam, native_size = camera(view, 3.9, 57.37)
    for phase in keys:
        scene.frame_set(phase)
        path = work / f'{view}_{phase:02d}.png'
        backup(path)
        gk.render_png(cam, path, native_size)
        views[view][str(phase)] = str(path)

movie_path = review / 'celebrate_game_timing_40fps.mp4'
backup(movie_path)
seq = bpy.data.scenes.new('Sentinel_Celebrate_Sequence')
editor = seq.sequence_editor_create()
t = 1
for phase in table['phases']:
    strip = editor.strips.new_image(f's{t}', paths[phase], channel=1, frame_start=t)
    strip.frame_final_duration = table['updates_per_entry']
    t += table['updates_per_entry']
render = seq.render
render.resolution_x, render.resolution_y, render.resolution_percentage = size[0], size[1], 100
render.fps, render.fps_base = 40, 1.0
render.use_sequencer, render.use_compositing = True, False
render.image_settings.file_format = 'FFMPEG'
render.ffmpeg.format, render.ffmpeg.codec = 'MPEG4', 'H264'
render.ffmpeg.constant_rate_factor, render.ffmpeg.ffmpeg_preset = 'HIGH', 'GOOD'
seq.frame_start, seq.frame_end = 1, t - 1
render.filepath = str(movie_path)
bpy.ops.render.render(animation=True, scene=seq.name)
bpy.data.scenes.remove(seq)
clip = bpy.data.movieclips.load(str(movie_path))
assert clip.frame_duration == 465 and tuple(clip.size) == size
bpy.data.movieclips.remove(clip)

manifest = {'celebrate': {'keys': keys, 'labels': labels, 'views': views,
                          'movie': str(movie_path), 'movie_frames': 465,
                          'fps': 40, 'carrier_entries': 155, 'updates_per_entry': 3}}
out = work / 'review_manifest.json'
backup(out)
out.write_text(json.dumps(manifest, indent=2), encoding='utf8')
print('SENTINEL_CELEBRATE_REVIEW', out)
