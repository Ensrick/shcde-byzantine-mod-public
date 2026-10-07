"""Game-camera colour and team-mask passes of the Lord, for team-colour previews (Claude, 2026-10-06).

Author 2026-10-06: "The cloak is a light Salmon. Can you show me preview's with the game's RGB? Use
the in-game Crusader lord's team colored element samples to get the RGB values to more closely
match what we need for the brightness of his team-colored elements."

blender -b <cloaked/Lord_<action>.blend> --python team_preview.py -- <out_dir> <frame> <grey> [azimuths=30,210]

- Camera as the sprites: orthographic, 30 degrees elevation (sprite_config.json), at the Lord's
  in-game size (57.37 px/m x 1.112: his sprites are rendered larger, author 2026-10-06), lit with
  the configured preset; Cycles.
- Team-coloured materials (flagged team_colour or lord_team_colour: the cloak, the padded
  sleeves, the skirt edging) render as a neutral grey of linear value <grey>, the way the game's
  team parts are stored (the stock Lord's are neutral grey); the game multiplies them by the
  player colour.
- A second pass renders the team mask: team materials flat red, everything else black.
Writes <view>_colour.png and <view>_mask.png per azimuth and team_stats.json; team_board.py
measures the team pixels' brightness and composes the eight-colour board.
"""
import bpy, json, math, sys
import numpy as np
from pathlib import Path
from mathutils import Vector
HERE = Path(__file__).resolve().parent; ART = HERE.parents[1]
sys.path[:0] = [str(ART / 'tools'), str(ART / 'hoplite/sprites')]
import gear_kit as gk, render_sprites as rs

A = sys.argv[sys.argv.index('--') + 1:]
out = Path(A[0]); out.mkdir(parents=True, exist_ok=True); frame = int(A[1]); grey = float(A[2])
azimuths = [float(x) for x in A[3].split(',')] if len(A) > 3 else [30.0, 210.0]
cfg = json.loads((ART / 'hoplite/sprites/sprite_config.json').read_text())
sc = bpy.context.scene
rs.setup_render(cfg, 32); rs.setup_lights(cfg, cfg['lighting']['preset'])
sc.render.engine = 'CYCLES'; sc.cycles.samples = 32; sc.render.film_transparent = True
sc.frame_set(frame); bpy.context.view_layer.update()
PX_PER_M = cfg['px_per_m'] * 1.11242; SIZE = 256
for n in ('Ground',):
    if n in bpy.data.objects: bpy.data.objects[n].hide_render = True
def is_team(m): return bool(m and (m.get('team_colour') or m.get('lord_team_colour')))
team_mats = sorted({m.name for ob in sc.objects if ob.type == 'MESH' and not ob.hide_render for m in (s.material for s in ob.material_slots) if is_team(m)})
def flat(name, rgb, emit):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new('ShaderNodeOutputMaterial')
    if emit:
        e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*rgb, 1); nt.links.new(e.outputs[0], o.inputs[0])
    else:
        b = nt.nodes.new('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = .85
        nt.links.new(b.outputs[0], o.inputs[0])
    return m
neutral = flat('Lord team neutral', (grey, grey, grey), False)
red, black = flat('Lord mask team', (1, 0, 0), True), flat('Lord mask other', (0, 0, 0), True)
slots = [(ob, s) for ob in sc.objects if ob.type == 'MESH' for s in ob.material_slots]
saved = [(s, s.link, s.material) for _, s in slots]
def assign(fn):                                   # always from the original material
    for (ob, s), (_, _, m) in zip(slots, saved):
        s.link = 'OBJECT'; s.material = fn(m)
def restore():
    for s, link, m in saved: s.link = link; s.material = m
cam = gk.ensure_camera('Lord team preview'); cam.data.type = 'ORTHO'; cam.data.ortho_scale = SIZE / PX_PER_M
target = Vector((0, 0, .95)); el = math.radians(cfg['camera']['elevation_deg'])
sc.render.resolution_x = sc.render.resolution_y = SIZE; sc.render.resolution_percentage = 100
stats = {}
for az in azimuths:
    a = math.radians(az)
    d = Vector((math.sin(a) * math.cos(el), -math.cos(a) * math.cos(el), math.sin(el)))   # az 0 = looking from -Y (front)
    cam.location = target + d * 30; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    view = f'az{int(az):03d}'
    assign(lambda m: neutral if is_team(m) else m)
    sc.view_settings.view_transform = cfg['render']['view_transform']
    gk.render_png(cam, out / f'{view}_colour.png', (SIZE, SIZE))
    assign(lambda m: red if is_team(m) else black)
    sc.view_settings.view_transform = cfg['render']['mask_view_transform']
    gk.render_png(cam, out / f'{view}_mask.png', (SIZE, SIZE))
    restore(); sc.view_settings.view_transform = cfg['render']['view_transform']
    stats[view] = [f'{view}_colour.png', f'{view}_mask.png']
(out / 'team_stats.json').write_text(json.dumps(dict(grey_linear=grey, team_materials=team_mats, px_per_m=PX_PER_M, frame=frame, views=stats), indent=1))
print('## team preview', grey, stats, team_mats, flush=True)
