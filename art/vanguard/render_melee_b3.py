"""Review just the sixth-list sword blocks at Skirmisher game timing."""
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
shield = bpy.data.objects['Vanguard_Kite_Shield_Melee']
old_shield = bpy.data.objects['Vanguard_Kite_Shield']
review, work = HERE / 'review', HERE / '_work' / 'melee_b3'
review.mkdir(exist_ok=True)
work.mkdir(parents=True, exist_ok=True)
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
old_shield.hide_render = True
shield.hide_render = False
bpy.data.objects['Vanguard_Sword'].hide_render = False
for name in ('Vanguard_Javelin_Throw', 'Vanguard_Javelin_Left_A',
             'Vanguard_Javelin_Left_B', 'Vanguard_Javelin_Left_C'):
    bpy.data.objects[name].hide_render = True
ac.play(shield, bpy.data.actions['Vanguard_Kite_Shield_Melee_Path'])

states = {
    'sword_thrust': ('Vanguard_Sword_Thrust', range(1, 17),
                     [1, 4, 8, 10, 12, 13, 15, 16],
                     ['guard', 'draw', 'weight back', 'drive', 'contact', 'follow', 'recover', 'guard']),
    'sword_swing': ('Vanguard_Sword_Swing', range(17, 33),
                    [17, 20, 24, 26, 28, 29, 31, 32],
                    ['guard', 'raise', 'cocked', 'cut', 'contact', 'follow', 'recover', 'guard']),
}
# `-- sword_thrust` renders only the named blocks (a look check of one); none given renders both.
only = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
if only:
    states = {k: v for k, v in states.items() if k in only}


def camera(view, ortho, ppm):
    root.rotation_euler.z = math.radians(90 if view == 'g1' else 0)
    if view == '3q':
        cam = gk.three_quarter_camera(name='Vanguard_Melee_3Q')
        gk.aim_camera(cam, (0, -.20, 1.12), (2.7, 5.0, -.85), ortho)
    else:
        cam = gk.game_camera(name='Vanguard_Melee_Game')
        e = math.radians(30)
        gk.aim_camera(cam, (0, -.20, 1.12), (0, math.cos(e), -math.sin(e)), ortho)
    size = (2 * round(ortho * ppm / 2), 2 * round(2.65 * ppm / 2))
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = size
    return cam, size


def movie(paths, size, label):
    out = review / f'{label}_game_timing_40fps.mp4'
    backup(out)
    seq = bpy.data.scenes.new('Vanguard_' + label + '_Sequence')
    editor = seq.sequence_editor_create()
    t = 1
    for _ in range(2):
        for path in paths:
            strip = editor.strips.new_image(f's{t}', path, channel=1, frame_start=t)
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
    assert clip.frame_duration == 128 and tuple(clip.size) == size
    bpy.data.movieclips.remove(clip)
    return str(out)


manifest = {}
for label, (action, phases, keys, labels) in states.items():
    ac.play(rig, bpy.data.actions[action])
    outdir = work / label
    outdir.mkdir(exist_ok=True)
    cam, size = camera('3q', 3.6, 145.0)
    paths = []
    for phase in phases:
        scene.frame_set(phase)
        path = outdir / f'3q_{phase:02d}.png'
        backup(path)
        gk.render_png(cam, path, size)
        paths.append(str(path))
    views = {'3q': {str(p): str(outdir / f'3q_{p:02d}.png') for p in keys}}
    for view in ('g1', 'g3'):
        cam, native_size = camera(view, 3.6, 57.37)
        views[view] = {}
        for phase in keys:
            scene.frame_set(phase)
            path = outdir / f'{view}_{phase:02d}.png'
            backup(path)
            gk.render_png(cam, path, native_size)
            views[view][str(phase)] = str(path)
    manifest[label] = {'keys': keys, 'labels': labels, 'views': views,
                       'movie': movie(paths, size, label), 'movie_frames': 128,
                       'fps': 40, 'updates_per_phase': 4}

path = HERE / '_work' / 'review_manifest.json'
backup(path)
path.write_text(json.dumps(manifest, indent=2), encoding='utf8')
print('VANGUARD_MELEE_REVIEW', path)
