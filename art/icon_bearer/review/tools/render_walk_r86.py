"""R86 walk: Cycles production preview of the last simulated cycle (source materials, red team tint).

Views: front quarter, left side, rear, and the 30-degree game camera (front quarter). Every frame of
the 24-frame (0.8 s) review cycle. --probe renders four phases only.
"""
import bpy, sys, ast, math, json, hashlib
from pathlib import Path
import numpy as np
from mathutils import Vector
ROOT = Path(__file__).resolve().parents[4]; OUT = Path(bpy.data.filepath).parent
rep = json.loads((OUT / 'receipt.json').read_text())
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest() == rep['candidate_sha256']
sys.path.insert(0, str(ROOT / 'art/icon_bearer')); import ib_common as ib
scene = bpy.context.scene; rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
ib.b1.ac.play(rig, bpy.data.actions[rep['action']])
# Team tint exactly as the R64-R85 production previews (team_cloth_r35 tint, red).
skirt = bpy.data.materials['IB_Skirt_Solid_Team']; banner = bpy.data.materials['IB_Banner_Team']; plume = bpy.data.materials['IB_Plume_Team_Horsehair']
tex = plume.node_tree.nodes['Principled BSDF'].inputs['Base Color'].links[0].from_node; maps = dict(plume['team_images'])
sleeve_mats = [bpy.data.materials['IB_R35_Team_Lower_Sleeves']]
STRENGTH = .94; NEUTRAL = .42; linear = lambda rgb: np.where(rgb > .04045, ((np.maximum(rgb, 0) + .055) / 1.055) ** 2.4, rgb / 12.92)
parsed = ast.parse(Path(__file__).with_name('team_cloth_r35.py').read_text())
exec(compile(ast.Module(body=[n for n in parsed.body if isinstance(n, ast.FunctionDef) and n.name in ('tint', 'tint_factor')], type_ignores=[]), '<tint>', 'exec'))
tint('red'); bpy.data.materials['IB_R41_Team_Wool'].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*(.42 * tint_factor('red', .94)), 1)
names = {r['object'] for r in rep['native_cloths']}
for o in bpy.data.objects:
    if o.get('collision_source'): o.hide_viewport = True
    for m in o.modifiers:
        if m.type == 'CLOTH': m.show_viewport = o.name in names; m.show_render = m.show_viewport
    if o.hide_render and any(m.type == 'CLOTH' for m in o.modifiers): o.hide_viewport = True
scene.render.engine = 'CYCLES'; scene.cycles.samples = 8; scene.cycles.use_denoising = True; scene.cycles.use_animated_seed = False
prefs = bpy.context.preferences.addons['cycles'].preferences; gpu = []
for backend in ('OPTIX', 'CUDA'):
    try:
        prefs.compute_device_type = backend; prefs.get_devices(); gpu = [d for d in prefs.devices if d.type == backend]
        if gpu:
            for d in prefs.devices: d.use = d in gpu
            scene.cycles.device = 'GPU'; break
    except (TypeError, ValueError, RuntimeError): continue
if not gpu: scene.cycles.device = 'CPU'
print('## R86 Cycles', scene.cycles.device, [d.name for d in gpu], flush=True)
scene.render.resolution_x = 384; scene.render.resolution_y = 512; scene.render.resolution_percentage = 100
VIEWS = [('quarter', -35, 8), ('side', -90, 4), ('rear', 160, 8), ('game', -35, 30)]
WIDE = '--wide' in sys.argv            # deaths: frame the corpse and the dropped standard where they come to rest
TARGET, ORTHO = Vector((.12, -.02, 1.50)), 3.6
if WIDE:
    scene.frame_set(scene.frame_end); bpy.context.view_layer.update()
    std = bpy.data.objects['IB_Icon_Standard']; zs = [v.co.z for v in std.data.vertices]
    pts = [std.matrix_world @ Vector((0, 0, min(zs))), std.matrix_world @ Vector((0, 0, max(zs)))]
    pts += [rig.matrix_world @ rig.pose.bones[b].head for b in ('Head', 'pelvis', 'foot_l', 'foot_r', 'hand_l', 'hand_r')] + [Vector((0, 0, 0))]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts))); hi = Vector((max(p.x for p in pts), max(p.y for p in pts)))
    TARGET = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, 0.55)); ORTHO = max(hi.x - lo.x, hi.y - lo.y) + 1.4
    VIEWS = [('quarter', -35, 28), ('side', -90, 18), ('rear', 160, 28), ('game', -35, 30)]
def camera(az, elev):
    target = TARGET; a, e = math.radians(az), math.radians(elev)
    scene.camera.location = target + 12 * Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    scene.camera.rotation_euler = (target - scene.camera.location).to_track_quat('-Z', 'Y').to_euler()
    scene.camera.data.type = 'ORTHO'; scene.camera.data.ortho_scale = ORTHO
a0, a1 = rep['frames']['review_cycle']
STEP = next((int(x.split('=', 1)[1]) for x in sys.argv if x.startswith('--step=')), 1)   # every Nth frame (long idles)
frames = list(range(a0, a1, STEP))
if '--probe' in sys.argv: frames = frames[::6]
PHASES = '--phases' in sys.argv        # one-shot: the 24 sprite phases at their exact (fractional) frames
if PHASES:
    frames = json.loads((OUT / 'body_receipt.json').read_text())['frames']['phase_frames']
    VIEWS = [v for v in VIEWS if v[0] in ('game', 'quarter')]
FR = OUT / ('probe' if '--probe' in sys.argv else ('phases' if PHASES else 'frames')); FR.mkdir(exist_ok=True)
for view, az, elev in VIEWS:
    camera(az, elev)
    for i, f in enumerate(frames):
        scene.frame_set(int(math.floor(f)), subframe=f % 1); bpy.context.view_layer.update()
        scene.render.filepath = str(FR / f'{view}_{i:03}.png'); bpy.ops.render.render(write_still=True)
    print('## R86 rendered', view, flush=True)
(OUT / ('render_probe.json' if '--probe' in sys.argv else ('render_phases.json' if PHASES else 'render_receipt.json'))).write_text(json.dumps({
    'candidate_sha256': rep['candidate_sha256'], 'frames': frames, 'fps': 30, 'step': STEP, 'wide': WIDE, 'target': list(TARGET), 'ortho': ORTHO, 'phases': PHASES, 'views': {v: [az, el] for v, az, el in VIEWS},
    'method': 'Cycles 8 samples, denoised, fixed seed; source production lights/materials, red team tint. Native cloth caches; no painted or generated motion.'}, indent=1))
