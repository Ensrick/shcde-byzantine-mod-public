"""Render only the Sentinel axe blows, following the Archer's actual tables."""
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
shield = bpy.data.objects['Sentinel_Shield_Held_Melee']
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
             'Sentinel_Shield_Back', 'Sentinel_Shield_Held',
             'Sentinel_Bow_Carry', 'Sentinel_Bowstring_Carry',
             'Sentinel_Bow_Low_Carry', 'Sentinel_Bowstring_Low_Carry'):
    obj = bpy.data.objects.get(name)
    if obj:
        obj.hide_render = True
shield.hide_render = False
bpy.data.objects['Sentinel_Hand_Axe'].hide_render = False
bpy.data.objects['Sentinel_Hip_Quiver'].hide_render = False
ac.play(shield, bpy.data.actions['Sentinel_Shield_Held_Melee_Path'])
ac.play(rig, bpy.data.actions['Sentinel_Melee'])
sys.path.insert(0, str(HERE / 'gear'))
import sentinel_gear as sg  # noqa: E402  (the author's bow, arrows, axe and the helmet's steel; render-time only)
sg.dress()

review = HERE / 'review'
work = HERE / '_work' / 'melee_b3'
review.mkdir(exist_ok=True)
work.mkdir(parents=True, exist_ok=True)
states = {
    'melee_stab': {'order': [1, 2, 3, 4, 5, 6, 6, 6, 5, 4, 3, 2],
                   'keys': [1, 2, 3, 4, 5, 6],
                   'labels': ['guard', 'draw', 'weight back', 'drive', 'contact', 'follow']},
    'melee_swing': {'order': [1, 10, 11, 12, 11, 10],
                    'keys': [1, 10, 11, 12],
                    'labels': ['guard', 'wind-up', 'contact', 'follow']},
}


def camera(view, ortho, ppm):
    root.rotation_euler.z = math.radians(90 if view == 'g1' else 0)
    if view == '3q':
        cam = gk.three_quarter_camera(name='Sentinel_Melee_3Q')
        gk.aim_camera(cam, (0, -.18, 1.10), (2.7, 5.0, -.85), ortho)
    else:
        cam = gk.game_camera(name='Sentinel_Melee_Game')
        angle = math.radians(30)
        gk.aim_camera(cam, (0, -.18, 1.10), (0, math.cos(angle), -math.sin(angle)), ortho)
    size = (2 * round(ortho * ppm / 2), 2 * round(2.65 * ppm / 2))
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = size
    return cam, size


def movie(paths, order, size, label):
    out = review / f'{label}_game_timing_40fps.mp4'
    backup(out)
    seq = bpy.data.scenes.new('Sentinel_' + label + '_Sequence')
    editor = seq.sequence_editor_create()
    t = 1
    for _ in range(2):
        for phase in order:
            strip = editor.strips.new_image(f's{t}', paths[phase], channel=1, frame_start=t)
            strip.frame_final_duration = 4
            t += 4
    render = seq.render
    render.resolution_x, render.resolution_y, render.resolution_percentage = size[0], size[1], 100
    render.fps, render.fps_base = 40, 1.0
    render.use_sequencer, render.use_compositing = True, False
    render.image_settings.file_format = 'FFMPEG'
    render.ffmpeg.format, render.ffmpeg.codec = 'MPEG4', 'H264'
    render.ffmpeg.constant_rate_factor, render.ffmpeg.ffmpeg_preset = 'HIGH', 'GOOD'
    seq.frame_start, seq.frame_end = 1, t - 1
    render.filepath = str(out)
    bpy.ops.render.render(animation=True, scene=seq.name)
    bpy.data.scenes.remove(seq)
    clip = bpy.data.movieclips.load(str(out))
    assert clip.frame_duration == (96 if label == 'melee_stab' else 48)
    bpy.data.movieclips.remove(clip)
    return str(out), t - 1


manifest = {}
for label, spec in states.items():
    outdir = work / label
    outdir.mkdir(exist_ok=True)
    phases = sorted(set(spec['order']))
    cam, size = camera('3q', 3.4, 145.0)
    paths = {}
    for phase in phases:
        scene.frame_set(phase)
        path = outdir / f'3q_{phase:02d}.png'
        backup(path)
        gk.render_png(cam, path, size)
        paths[phase] = str(path)
    views = {'3q': {str(p): paths[p] for p in spec['keys']}}
    for view in ('g1', 'g3'):
        cam, native_size = camera(view, 3.4, 57.37)
        views[view] = {}
        for phase in spec['keys']:
            scene.frame_set(phase)
            path = outdir / f'{view}_{phase:02d}.png'
            backup(path)
            gk.render_png(cam, path, native_size)
            views[view][str(phase)] = str(path)
    movie_path, frames = movie(paths, spec['order'], size, label)
    manifest[label] = {'keys': spec['keys'], 'labels': spec['labels'], 'views': views,
                       'movie': movie_path, 'movie_frames': frames, 'fps': 40,
                       'carrier_order': spec['order'], 'updates_per_entry': 4}

out = work / 'review_manifest.json'
backup(out)
out.write_text(json.dumps(manifest, indent=2), encoding='utf8')
print('SENTINEL_MELEE_REVIEW', out)
