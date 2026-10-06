"""Apply the R18 stroke samples to the sleeve-joined dig scene through the guards, key, save, render phases.

Usage: blender -b ../../sleeve_join_r1/out/r16_sleeve_join.blend --python apply_motion.py -- motion.json OUTDIR
Every sample: frozen profile/skins (sleeves = frozen sleeve join), native anatomy incl. joint speed vs the
previous sample, Blender/FK match, actual palm/shaft contacts, both grasps relative to the shovel.
Refuses (no save) on any failure. Renders the 12 game phases (2-13) from side, front three-quarter and
an elevated game-like view, production materials.
"""
import bpy, sys, json, math, hashlib
from pathlib import Path
from mathutils import Matrix, Vector

H = Path(__file__).resolve().parent
A = H.parent
sys.path[:0] = [str(A / 'dig_r17')]
from contact_guard_r17 import ContactGuardR17

PRINTS_SHA = '174aee5940450c83100ce51181bc4cdfee793fd496b640fe2023ce17c0621786'
argv = sys.argv[sys.argv.index('--') + 1:]
motion = json.loads((H / argv[0]).read_text())
out = H / argv[1]
out.mkdir(parents=True, exist_ok=True)
scene = bpy.context.scene
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
source = Path(bpy.data.filepath)
sourcehash = hashlib.sha256(source.read_bytes()).hexdigest()
g = ContactGuardR17(rig, A / 'dig_grip_r14' / 'surface_calibration.json', PRINTS_SHA)
for o in bpy.data.objects:
    if o.animation_data:
        o.animation_data.action = None
        for track in o.animation_data.nla_tracks:
            track.mute = True
mount = Matrix(json.loads((A / 'dig_complete_r13' / 'out' / 'cycle_checks.json').read_text())['equipment']['shield_mount'])
shovel = bpy.data.objects['B3_Shovel']
shield = bpy.data.objects['Byzantine_Left_Forearm_Shield']
soil = bpy.data.objects['B3_Soil_Lump']
for o in bpy.data.objects:
    if o.name.startswith('B3_Soil_Clod'):
        o.hide_render = True
HREL = {s: Matrix(motion['hand_rel_tool'][s]) for s in 'lr'}
scene.render.fps = 40
scene.frame_start = 1
scene.frame_end = len(motion['samples'])
prev = None
rows = []
for i, smp in enumerate(motion['samples']):
    frame = i + 1
    scene.frame_set(frame)
    tool = Matrix(smp['tool'])

    def apply():
        for n, v in g.profile['reference_basis'].items():
            rig.pose.bones[n].matrix_basis = Matrix(v)
        for n, v in smp['body'].items():
            rig.pose.bones[n].rotation_euler = [math.radians(x) for x in v['euler']]
            rig.pose.bones[n].location = v.get('location', [0, 0, 0])
        shovel.matrix_world = rig.matrix_world @ tool

    g.attempt_pose(apply, prev, 1 / 40 if prev else None)
    bpy.context.view_layer.update()
    shield.matrix_world = rig.matrix_world @ rig.pose.bones['spine_02'].matrix @ mount
    soil.matrix_world = rig.matrix_world @ tool @ Matrix.Translation((0, -.032, 1.17)) @ Matrix.Diagonal((1, .6, .75, 1))
    soil.hide_render = not smp['info']['soil']
    bpy.context.view_layer.update()
    fk = 0
    for n, m in smp['expected_fk'].items():
        err = max(abs(rig.pose.bones[n].matrix[r][c] - m[r][c]) for r in range(4) for c in range(4))
        fk = max(fk, err)
        assert err < .001, ('Blender/FK mismatch', frame, n, err)
    sh = rig.matrix_world.inverted() @ shovel.matrix_world
    lock = {}
    for s in 'lr':
        rel = sh.inverted() @ rig.pose.bones['hand_' + s].matrix
        lock[s] = max(abs(rel[r][c] - HREL[s][r][c]) for r in range(4) for c in range(4))
        assert lock[s] < 1e-5, ('Grasp moved on shaft', frame, s, lock[s])
    prev = g.key_review(frame, prev, 1 / 40 if prev else None)
    for o in (shovel, shield, soil):
        o.rotation_mode = 'QUATERNION'
        for prop in ('location', 'rotation_quaternion', 'scale', 'hide_render'):
            o.keyframe_insert(prop, frame=frame)
    rows.append({'frame': frame, 'game_phase': smp['info']['game_phase'], 'fk_max_error': fk, 'grasp_error': lock, 'info': smp['info'], 'contacts': g.samples[-1]['contacts']})
    print('VERIFIED', frame, smp['info']['game_phase'], 'fk %.1e' % fk, flush=True)
for o in [rig, shovel, shield, soil]:
    if o.animation_data and o.animation_data.action:
        for fc in o.animation_data.action.fcurves:
            for k in fc.keyframe_points:
                k.interpolation = 'CONSTANT'
rig.animation_data.action.name = 'Hoplite_Dig_R19_Shove_Lift_Phases_2_13'
rig['r19_review_scope'] = 'R19 dig stroke (blade beside the left foot, inside the stance), game phases 2-13 (shove in, lift mud); recover (1) and throw (14-15) not authored; author review pending.'
scene.frame_set(1)
bpy.context.view_layer.update()
blend = out / 'hoplite_dig_r19.blend'
g.save_review(blend, len(motion['samples']))
# Renders: game phases only.
cam = scene.camera
scene.render.resolution_x = scene.render.resolution_y = 560
scene.render.resolution_percentage = 100
scene.render.film_transparent = False
scene.cycles.samples = 20
scene.render.threads_mode = 'FIXED'
scene.render.threads = 2
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'
prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == 'OPTIX'
scene.cycles.device = 'GPU'
focus = Vector((0.0, -0.35, 0.62))
views = {'side': (Vector((-4, -0.4, 0.6)), 2.3), 'front34': (Vector((-2.8, -4, 1.5)), 2.3), 'game': (Vector((-2.4, -2.4, 3.0)), 2.3)}
frames_dir = out / 'frames'
frames_dir.mkdir(exist_ok=True)
for row in rows:
    if not row['game_phase']:
        continue
    scene.frame_set(row['frame'])
    for name, (off, scale) in views.items():
        cam.location = focus + off
        cam.rotation_euler = (-off).to_track_quat('-Z', 'Y').to_euler()
        cam.data.ortho_scale = scale
        scene.render.filepath = str(frames_dir / f'{name}_p{row["game_phase"]:02d}.png')
        bpy.ops.render.render(write_still=True)
assert hashlib.sha256(source.read_bytes()).hexdigest() == sourcehash, 'Source scene changed'
(out / 'motion_checks.json').write_text(json.dumps({'source': str(source), 'source_sha256': sourcehash, 'blend': str(blend),
    'blend_sha256': hashlib.sha256(blend.read_bytes()).hexdigest(), 'samples': len(rows), 'fps': 40, 'game_phases': '2-13 at 10 fps',
    'rows': rows, 'author_approved': False, 'installed': False}, indent=1) + '\n')
print('R19_MOTION_SAVED', len(rows), flush=True)
