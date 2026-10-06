"""Review renders of a posed Hoplite scene with the approved production look (team colour shown).

Same render-copy material steps as review/tools/atlas_clip.py and the installed sprite config
(sprites/candidates/sleeve_match/sprite_config.candidate.json): sleeves match trousers, team regions marked
and neutralised, render material remap, brushed-steel helmet, config lights; then a mask pass, tinted with
atlas_gif's red team colour. The scene file is not saved.
Usage: blender -b POSED.blend --python prod_render.py -- OUTDIR TAG [FOCUS_X FOCUS_Y FOCUS_Z]
"""
import bpy, sys, os, json, math
from pathlib import Path
from mathutils import Vector
import numpy as np

H = Path(__file__).resolve().parent
HOP = H.parents[1]
sys.path[:0] = [str(HOP / 'sleeve_join_r1'), str(HOP / 'actions'), str(HOP / 'sprites'), str(HOP / 'gear')]
sys.dont_write_bytecode = True
os.environ['HOPLITE_HELMET'] = 'metal'
import render_sprites as rs  # noqa: E402
import sleeve_colour_r2 as sleeve_colour, helmet_metal  # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:]
out, tag = Path(argv[0]).resolve(), argv[1]
focus = Vector([float(a) for a in argv[2:5]]) if len(argv) >= 5 else Vector((0, -0.2, 0.6))
out.mkdir(parents=True, exist_ok=True)
cfg = json.loads((HOP / 'sprites' / 'candidates' / 'sleeve_match' / 'sprite_config.candidate.json').read_text())
TEAM_RED = np.array((220, 57, 46)) / 255.0

sleeve_colour.apply(cfg.get('sleeve_colour_candidate'))
touched, regions = rs.mark_team_region(None, cfg['team_colour'])
rs.remap_render_materials(cfg.get('render_material_overrides', []))
rs.helmet_material_override(cfg['render'].get('helmet_material_candidate'))
helmet_metal.apply_from_env()
by_mat = cfg['team_colour'].get('neutral_albedo_by_material', {})
for m in touched:
    rs.neutralize_team(bpy.data.materials[m], by_mat.get(m, cfg['team_colour']['neutral_albedo']))
rs.setup_render(cfg, 32)
rs.setup_lights(cfg, cfg['lighting']['preset'])
scene = bpy.context.scene
scene.cycles.device = 'GPU'
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == 'OPTIX'
scene.render.resolution_x = scene.render.resolution_y = 640
for o in bpy.data.objects:
    if o.name in ('Ground', 'R13_Review_Ground') or o.name.startswith('IK_') or o.name.startswith('grip_'):
        o.hide_render = True
mask_mat = rs.mask_material()
cam = scene.camera
if cam is None:
    cd = bpy.data.cameras.new('ReviewCam'); cam = bpy.data.objects.new('ReviewCam', cd); scene.collection.objects.link(cam); scene.camera = cam
cam.data.type = 'ORTHO'
vl = bpy.context.view_layer


def load(path):
    im = bpy.data.images.load(str(path), check_existing=False)
    a = np.array(im.pixels[:], dtype=np.float64).reshape(im.size[1], im.size[0], 4)
    bpy.data.images.remove(im)
    return a


views = [('front', (0, -4, .8)), ('right', (-4, 0, .5)), ('left', (4, 0, .5)), ('front34', (-2.8, -4, 1.5)), ('game', (-2.4, -2.4, 3.0))]
for name, off in views:
    o = Vector(off)
    cam.location = focus + o
    cam.rotation_euler = (-o).to_track_quat('-Z', 'Y').to_euler()
    cam.data.ortho_scale = 2.0
    vl.material_override = None
    rs.set_view(scene, cfg['render']['view_transform'], cfg['render']['look'])
    bp = out / f'{tag}_{name}_beauty.png'; rs.render_to(bp)
    vl.material_override = mask_mat
    rs.set_view(scene, cfg['render']['mask_view_transform'])
    mp = out / f'{tag}_{name}_mask.png'; rs.render_to(mp)
    vl.material_override = None
    b, m = load(bp), load(mp)
    amt = m[:, :, 0:1]
    rgb = b[:, :, :3] * (1 - amt + amt * TEAM_RED)
    alpha = b[:, :, 3:4]
    bg = np.array((0.86, 0.85, 0.82))
    comp = rgb * alpha + bg * (1 - alpha)
    img = bpy.data.images.new(f'{tag}_{name}', b.shape[1], b.shape[0], alpha=False)
    img.pixels = np.concatenate([comp, np.ones_like(alpha)], axis=2).ravel().tolist()
    img.filepath_raw = str(out / f'{tag}_{name}.png'); img.file_format = 'PNG'; img.save()
    print('PROD_VIEW', name, flush=True)
print('PROD_RENDER_DONE', json.dumps(regions), flush=True)
