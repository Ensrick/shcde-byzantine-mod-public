"""Close-up renders of the rebuilt Lord around a point (Claude, 2026-10-05).

blender -b <scene.blend> --python closeup.py -- <out_dir> <frames comma list> <x,y,z target> [ortho]
Eevee, sprite lights, helmet tint; views front, quarter, side, top. Scene not saved.
"""
import bpy, json, sys
from pathlib import Path
from mathutils import Vector
HERE = Path(__file__).resolve().parent; ART = HERE.parents[1]
sys.path[:0] = [str(ART / 'tools'), str(ART / 'hoplite/sprites')]
import gear_kit as gk, render_sprites as rs
A = sys.argv[sys.argv.index('--') + 1:]
out = Path(A[0]); out.mkdir(parents=True, exist_ok=True)
frames = [int(x) for x in A[1].split(',')]; target = Vector([float(x) for x in A[2].split(',')]); ortho = float(A[3]) if len(A) > 3 else .9
sc = bpy.context.scene
cfg = json.loads((ART / 'hoplite/sprites/sprite_config.json').read_text()); rs.setup_render(cfg, 8); rs.setup_lights(cfg, cfg['lighting']['preset'])
hp = ART / 'lord/model_edits/hammered_helmet_r37.py'; ns = {'__file__': str(hp)}
exec(compile(hp.read_text().split("if MODE=='build':")[0], str(hp), 'exec'), ns); ns['tint']()
sys.path.insert(0, str(HERE.parent / 'varangian_base')); import game_team_tint; game_team_tint.apply(1)   # team parts in the game's red, matched brightness
sc.render.engine = 'BLENDER_EEVEE_NEXT'; sc.eevee.taa_render_samples = 32
# Optional diagnostic tint (in memory only): LORD_TINT="cape=green,sleeves=blue"
import os
def flat(name, rgb):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*rgb, 1); o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o.inputs[0]); return m
TINTS = {'green': (0, 1, 0), 'blue': (0, .3, 1), 'yellow': (1, 1, 0), 'magenta': (1, 0, 1)}
GROUPS = {'cape': ['Lord_R43_Settled_Cape'], 'sleeves': ['Lord_Guard_R3_Bound_Sleeve_L', 'Lord_Guard_R3_Bound_Sleeve_R', 'Male_Peasant_Arms'], 'jacket': ['Male_Peasant_Body'], 'cuirass': ['Lord_R14_Lamellar_Torso']}
for item in filter(None, os.environ.get('LORD_TINT', '').split(',')):
    g, c = item.split('='); mat = flat('diag ' + g, TINTS[c])
    for n in GROUPS[g]:
        ob = bpy.data.objects.get(n)
        if ob:
            for sl in ob.material_slots: sl.link = 'OBJECT'; sl.material = mat
# Optional static pose instead of the action: LORD_POSE=<transfer_motion.py json> (its frame 0)
if os.environ.get('LORD_POSE'):
    from mathutils import Matrix
    rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
    if rig.animation_data: rig.animation_data.action = None
    pose = json.loads(Path(os.environ['LORD_POSE']).read_text())['frames'][0]['pose']
    for pb in rig.pose.bones:
        pb.matrix_basis = Matrix([list(r) for r in pose[pb.name]]) if pb.name in pose else Matrix.Identity(4)
    mace = bpy.data.objects.get('Lord_Drawn_Spathion')
    if mace: mace.hide_render = True
cam = gk.ensure_camera('Lord closeup')
for v, d in {'front': (0, -1, .1), 'quarter': (-.7, -.7, .15), 'side': (-1, 0, .1), 'top': (-.3, -.5, .8)}.items():
    cam.location = target + Vector(d).normalized() * 5; cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = ortho
    for f in frames:
        sc.frame_set(f); bpy.context.view_layer.update(); gk.render_png(cam, out / f'{v}_{f:03d}.png', (420, 420))
print('## closeups', out, flush=True)
