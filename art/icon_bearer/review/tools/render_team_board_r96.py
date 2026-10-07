"""Icon Bearer R96: the team colours on the 3D model, all eight player colours, before any sprite export.

Author 2026-10-06: "It was too light in 3D probably as well ... I should've viewed the colors on his 3D model first."
Opens the approved R89 idle scene read only (review render setup: receipt action, native cloths, Cycles GPU, the
scene's own production lights), sets every team material to its neutral albedo x TEAM_SCALE (the sprite export's
darkening, unit_icon_bearer_final.py) times the player colour in linear light, which is the game's TeamColour
multiply at mask 1.0, and renders a quarter and a rear view per colour.
  blender -b <idle LOCAL.blend> --python render_team_board_r96.py -- <out dir> [team scale]
"""
import bpy, sys, json, math
from pathlib import Path
from mathutils import Vector
args = [a.strip("'\"") for a in sys.argv[sys.argv.index('--') + 1:]]
OUT = Path(args[0]); OUT.mkdir(parents=True, exist_ok=True)
SCALE = float(args[1]) if len(args) > 1 else 0.374
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'art/tools')); import anim_cookbook as ac
rep = json.loads((Path(bpy.data.filepath).parent / 'receipt.json').read_text())
sc = bpy.context.scene; rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
ac.play(rig, bpy.data.actions[rep['action']])
names = {r['object'] for r in rep['native_cloths']}
for o in bpy.data.objects:
    if o.get('collision_source'): o.hide_viewport = True
    for m in o.modifiers:
        if m.type == 'CLOTH': m.show_viewport = o.name in names; m.show_render = m.show_viewport
    if o.hide_render and any(m.type == 'CLOTH' for m in o.modifiers): o.hide_viewport = True
# player colours 1-8 (spriteLoader.defaultColours), the game multiplies in sRGB; linear albedo x linear(colour)
PALETTE = {1: ('red', (0.800, 0.109, 0.219)), 2: ('blue', (0.058, 0.572, 0.831)), 3: ('orange', (0.945, 0.478, 0.121)),
           4: ('yellow', (1.000, 0.823, 0.137)), 5: ('purple', (0.654, 0.156, 0.764)), 6: ('black', (0.435, 0.435, 0.435)),
           7: ('light blue', (0.274, 0.992, 0.984)), 8: ('green', (0.301, 0.831, 0.129))}
lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
M = bpy.data.materials
flat = [M[n] for n in ('IB_Skirt_Solid_Team', 'IB_Banner_Team', 'IB_R41_Team_Wool')]
sleeves = [M[n] for n in ('IB_R35_Team_Lower_Sleeves', 'IB_R35_Team_Upper_Sleeves')]
plume = M['IB_Plume_Team_Horsehair']; nt = plume.node_tree
tex = nt.nodes['Principled BSDF'].inputs['Base Color'].links[0].from_node
tex.image = bpy.data.images[dict(plume['team_images'])['neutral']]
mul = nt.nodes.new('ShaderNodeMix'); mul.data_type, mul.blend_type = 'RGBA', 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
nt.links.new(tex.outputs['Color'], mul.inputs[6]); nt.links.new(mul.outputs[2], nt.nodes['Principled BSDF'].inputs['Base Color'])
def team(rgb):
    k = [SCALE * lin(c) for c in rgb]
    for m in flat: m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*(0.42 * x for x in k), 1)
    for m in sleeves: m.node_tree.nodes[m['team_tint_node']].inputs[1].default_value = k
    mul.inputs[7].default_value = (*k, 1)
sc.render.engine = 'CYCLES'; sc.cycles.samples = 32; sc.cycles.use_denoising = True; sc.cycles.use_animated_seed = False
prefs = bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
for d in prefs.devices: d.use = d.type == 'OPTIX'
sc.cycles.device = 'GPU'
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 420, 600, 100
a0 = rep['frames']['review_cycle'][0]; sc.frame_set(a0); bpy.context.view_layer.update()
TARGET, ORTHO = Vector((.12, -.02, 1.50)), 3.6
def camera(az, elev):
    a, e = math.radians(az), math.radians(elev)
    sc.camera.location = TARGET + 12 * Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    sc.camera.rotation_euler = (TARGET - sc.camera.location).to_track_quat('-Z', 'Y').to_euler()
    sc.camera.data.type = 'ORTHO'; sc.camera.data.ortho_scale = ORTHO
for i, (name, rgb) in PALETTE.items():
    team(rgb)
    for view, az, el in (('quarter', -35, 8), ('rear', 160, 8)):
        camera(az, el); sc.render.filepath = str(OUT / f'team_{i}_{view}.png'); bpy.ops.render.render(write_still=True)
    print('## team', i, name, flush=True)
(OUT / 'board_receipt.json').write_text(json.dumps({'scene': bpy.data.filepath, 'candidate_sha256': rep['candidate_sha256'], 'frame': a0,
    'team_scale': SCALE, 'neutral_albedo': 0.42, 'palette': PALETTE, 'method': 'linear albedo x team scale x linear(player colour) = game multiply at mask 1.0; review lights, Cycles 32 samples denoised'}, indent=1))
