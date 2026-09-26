"""Assemble eight uniform-scale outfit rigs, render the lineup and timed idle review."""

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from outfit_common import UNITS, backup, gk

WORK = HERE / '_work'
REVIEW = HERE / 'review'
WORK.mkdir(exist_ok=True)
REVIEW.mkdir(exist_ok=True)
scene = bpy.context.scene


def props_under(root):
    def underneath(o):
        p = o.parent
        while p:
            if p == root:
                return True
            p = p.parent
        return False
    return [o for o in bpy.data.objects if underneath(o)]


units = []
for idx, unit in enumerate(UNITS):
    if idx == 0:
        root = bpy.data.objects['Shared_Humanoid_Height']
        rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
        objects = props_under(root)
    else:
        filepath = HERE / f'outfit_{unit.lower()}.blend'
        with bpy.data.libraries.load(str(filepath), link=False) as (source, target):
            names = [n for n in source.objects if n not in
                     ('Ground', 'Camera', 'Key', 'Fill', 'Rim', 'Review camera')]
            original_names = list(names)
            target.objects = list(names)
        loaded = list(zip(original_names, target.objects))
        for old_name, obj in loaded:
            if obj is not None and obj.name not in scene.collection.objects:
                scene.collection.objects.link(obj)
        root = next(obj for name, obj in loaded if name == 'Shared_Humanoid_Height')
        rig = next(obj for name, obj in loaded if name == 'Shared_Humanoid_CC0_Rig')
        objects = [obj for _, obj in loaded if obj is not None]
    root.location.x = (idx - 3.5) * 0.86
    root['sol_unit'] = unit
    for obj in objects:
        if obj and obj.type == 'MESH' and obj.name.split('.')[0] in (
                'Byzantine_Right_Hand_Spear', 'Byzantine_Left_Forearm_Shield',
                'Shield_Leather_Forearm_Band', 'Shield_Band_upper_Rivet',
                'Shield_Band_lower_Rivet'):
            obj.hide_render = True
    assert rig.animation_data and rig.animation_data.action, (unit, rig.name)
    units.append((unit, root, rig))

ground = bpy.data.objects.get('Ground')
if ground:
    ground.hide_render = True

scene.render.engine = 'BLENDER_WORKBENCH'
scene.render.film_transparent = False
scene.display.render_aa = '8'
shade = scene.display.shading
shade.light = 'STUDIO'
shade.color_type = 'TEXTURE'
shade.show_shadows = True
shade.show_cavity = False
shade.show_object_outline = False
shade.show_specular_highlight = True
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'
scene.world.color = (0.24, 0.25, 0.27)
scene.render.image_settings.color_mode = 'RGB'
scene.render.resolution_percentage = 100
scene.render.fps = 40
scene.frame_start, scene.frame_end = 0, 60
scene.frame_set(0)

lineup_blend = HERE / 'outfit_lineup.blend'
backup(lineup_blend)
bpy.ops.wm.save_as_mainfile(filepath=str(lineup_blend))


def setup_view(kind, ppm):
    for unit, root, rig in units:
        root.rotation_euler.z = math.radians(90 if kind == 'g1' else 0)
    bpy.context.view_layer.update()
    width_m = 7.65 if kind != 'g1' else 7.8
    target = Vector((0, 0, 0.84))
    if kind == '3q':
        cam = gk.three_quarter_camera(name='Sol_Lineup_3Q')
        gk.aim_camera(cam, target, (2.7, 5.0, -0.85), width_m)
    else:
        cam = gk.game_camera(name='Sol_Lineup_Game')
        e = math.radians(30)
        gk.aim_camera(cam, target, (0, math.cos(e), -math.sin(e)), width_m)
    scene.camera = cam
    width_px = 2 * round(width_m * ppm / 2)
    height_px = 2 * round(2.5 * ppm / 2)
    scene.render.resolution_x = width_px
    scene.render.resolution_y = height_px
    return cam, (width_px, height_px)


stills = {}
for kind, ppm in (('g1', 57.37), ('g3', 57.37), ('3q', 156.0)):
    cam, size = setup_view(kind, ppm)
    scene.frame_set(0)
    path = WORK / f'lineup_{kind}.png'
    backup(path)
    gk.render_png(cam, path, size)
    stills[kind] = str(path)
    print('STILL', kind, size, path)

cam, size = setup_view('3q', 122.0)
movie_frames = []
for i, source_frame in enumerate(range(0, 61, 3)):
    scene.frame_set(source_frame)
    path = WORK / f'movie_{i:02d}.png'
    backup(path)
    gk.render_png(cam, path, size)
    movie_frames.append(str(path))

movie = REVIEW / 'lineup_idle_game_timing_40fps.mp4'
backup(movie)
seq = bpy.data.scenes.new('Sol_Outfit_Lineup_Sequence')
editor = seq.sequence_editor_create()
t = 1
for loop in range(2):
    for path in movie_frames:
        strip = editor.strips.new_image(f'lineup_{t}', path, channel=1, frame_start=t)
        strip.frame_final_duration = 2
        t += 2
r = seq.render
r.resolution_x, r.resolution_y, r.resolution_percentage = size[0], size[1], 100
r.fps, r.fps_base = 40, 1.0
r.use_sequencer, r.use_compositing = True, False
r.image_settings.file_format = 'FFMPEG'
r.ffmpeg.format, r.ffmpeg.codec = 'MPEG4', 'H264'
r.ffmpeg.constant_rate_factor, r.ffmpeg.ffmpeg_preset = 'HIGH', 'GOOD'
seq.frame_start, seq.frame_end = 1, t-1
r.filepath = str(movie)
bpy.ops.render.render(animation=True, scene=seq.name)
bpy.data.scenes.remove(seq)
clip = bpy.data.movieclips.load(str(movie))
assert clip.frame_duration == t - 1
bpy.data.movieclips.remove(clip)
manifest = {'units': UNITS, 'stills': stills, 'movie': str(movie),
            'movie_frames': t-1, 'fps': 40, 'motion_source': 'UAL2 Idle_Shield_Loop world retarget'}
(WORK / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf8')
print('LINEUP', json.dumps(manifest))
