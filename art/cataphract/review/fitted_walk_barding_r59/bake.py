"""R57 step 3: re-bake the hanging barding with the approved Blender Cloth settings, rigid parts pinned to the rig.

Opens the approved native-physics SETUP scene of the gait (canter R53 / walk R50; never written) and changes only
the armour solver INPUTS on R6/R7:
  - pin group R50_Upper_Sewn_Attachment: rigid vertices 1.0 (Blender Cloth moves weight-1 pins exactly with their
    target), every other vertex 0.35 (the approved distributed goal);
  - per-phase targets (shape keys Native_Walk_00..31) from targets_<gait>.npz (rehang.py): rigid vertices fastened at
    the fitted offset, hanging vertices at the approved trunk-carried targets re-hung from their fastened top;
  - collision exclusion group R50_Sewn_Contact_Exclusion = the rigid set (the approved recipe excluded its pins).
Mass, stiffness, damping, air drag, wind, collision settings, collider shape keys, topology and settle cycles are the
approved ones. Cloak and plume cloth are switched off (as canter_current_r53/simulate_armor.py does; the armour does
not collide with them). Kept samples: the approved window, frames 1+S*32 .. 1+(S+1)*32 (33 samples, S = settle cycles);
every later frame is also stored for diagnosis only.

    run_blender.ps1 -Script art/cataphract/review/rigid_barding_r57/bake.py -Tag claude_cat_r57_bake_canter -ScriptArgs gait=canter
Outputs: W/native_physics_raw_<gait>.npz, W/native_physics_all_<gait>.npz, W/physics_input_<gait>.npz,
W/Native_Physics_Baked_R57_<gait>.blend; bake_<gait>.json here.
"""
import bpy, json, sys, time
import numpy as np
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import common_r57 as C

ARGS = dict(a.split('=', 1) for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []))
gait = ARGS['gait']; G = C.GAITS[gait]
setup_sha = C.sha(G['setup'])
bpy.ops.wm.open_mainfile(filepath=str(G['setup']))
scene = bpy.context.scene
PERIOD = 32; SETTLE = int(ARGS.get('settle', G['settle_cycles'])); END = 1 + (SETTLE + 1) * PERIOD
EXTRA = int(ARGS.get('extra_cycles', '0')); LAST = END + EXTRA * PERIOD     # diagnosis only
RAMP = int(ARGS.get('ramp_cycles', '0'))
TEST = int(ARGS.get('test_frames', '0'))                                      # diagnosis: first frames only, then exit
if TEST: LAST = TEST
approved_in = np.load(C.approved_dir(gait) / 'physics_input.npz')
part = np.load(C.W / f'partition_{gait}.npz'); targets = np.load(C.W / f'targets_{gait}.npz')
report = {'pin_ramp_cycles': RAMP, 'gait': gait, 'setup_scene': str(G['setup']), 'setup_sha256': setup_sha, 'settle_cycles': SETTLE,
          'kept_frames': [1 + SETTLE * PERIOD, END], 'extra_cycles_for_diagnosis': EXTRA,
          'partition_sha256': C.sha(C.W / f'partition_{gait}.npz'), 'targets_sha256': C.sha(C.W / f'targets_{gait}.npz'), 'armor': {}}
garments = {}; inputs = {}; part_override = {}
for ob in scene.objects:
    for m in ob.modifiers:
        if m.type == 'CLOTH' and not any(n in ob.name for n in ('Quarter_Armor',)):
            m.show_viewport = m.show_render = False; report.setdefault('cloth_switched_off', []).append(ob.name)
for n in C.ARMOR:
    a = n.split('_')[1]; ob = bpy.data.objects[C.PHYS[n]]
    cloth = next(m for m in ob.modifiers if m.type == 'CLOTH')
    T0 = approved_in[n].astype(np.float64); R = part[f'rigid_{a}']; P = part[f'positions_{a}']
    assert T0.shape == P.shape and len(R) == len(ob.data.vertices), (n, T0.shape, P.shape, len(ob.data.vertices))
    keys = ob.data.shape_keys.key_blocks
    stored = np.array([[list(v.co) for v in keys[f'Native_Walk_{i:02d}'].data] for i in range(32)])
    report['armor'][n] = {'setup_keys_vs_approved_input_m': float(np.abs(stored - T0).max())}
    assert report['armor'][n]['setup_keys_vs_approved_input_m'] < 1e-5, 'setup scene does not hold the approved inputs'
    T = targets[n].astype(np.float64); assert T.shape == T0.shape and np.isfinite(T).all()
    assert (TEST and ARGS.get('free_targets') == '1') or np.abs(T[:, R] - targets['rigid|' + n][:, R]).max() < 1e-9, 'rigid targets must be the rig'
    if TEST and ARGS.get('control') == '1':    # diagnosis only: the approved partition and inputs through this script
        g0 = ob.vertex_groups['R50_Upper_Sewn_Attachment']
        R = np.array([any(x.group == g0.index and x.weight >= .99 for x in v.groups) for v in ob.data.vertices]); T = T0.copy()
        part_override[n] = R
    if TEST and ARGS.get('targets') == 'approved': T = T0.copy()            # diagnosis only: new partition, approved inputs
    for i in range(32): keys[f'Native_Walk_{i:02d}'].data.foreach_set('co', T[i].ravel())
    keys['Basis'].data.foreach_set('co', T[0].ravel()); ob.data.vertices.foreach_set('co', T[0].ravel()); ob.data.update()
    # Pin ramp: the bake starts in the approved (stable) input state and the targets morph to the R57 targets over the
    # first RAMP cycles (smoothstep), so the fastened top and the re-hung curtain arrive gradually. Rest shape = the
    # consistent R57 shape (Basis). Ramp key i = Basis + (approved_i - R57_i), weight 1 - r at the frames of phase i.
    if RAMP and not (TEST and ARGS.get('control') == '1'):
        basis = T[0]
        for i in range(32):
            kb = ob.shape_key_add(name=f'R57_Ramp_{i:02d}', from_mix=False); kb.data.foreach_set('co', (basis + T0[i] - T[i]).ravel())
            kb.value = 0.; frames = [f for f in range(1, RAMP * PERIOD + 2) if (f - 1) % PERIOD == i]
            for f in frames:
                t = (f - 1) / (RAMP * PERIOD); r = 3 * t * t - 2 * t ** 3
                for ff, val in ((f - 1, 0.), (f, 1. - r), (f + 1, 0.)):
                    if ff >= 0: kb.value = val; kb.keyframe_insert('value', frame=ff)
            kb.value = 0.
        for fc in ob.data.shape_keys.animation_data.action.fcurves:
            if 'R57_Ramp' in fc.data_path:
                for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    pin = ob.vertex_groups['R50_Upper_Sewn_Attachment']; pin.remove(list(range(len(R))))
    pin.add(np.where(R)[0].tolist(), 1., 'REPLACE'); pin.add(np.where(~R)[0].tolist(), .35, 'REPLACE')
    ex = ob.vertex_groups['R50_Sewn_Contact_Exclusion']; ex.remove(list(range(len(R)))); ex.add(np.where(R)[0].tolist(), 1., 'REPLACE')
    s = cloth.settings; co = cloth.collision_settings
    co.distance_min = .022  # R59 input collision gap, no post-bake geometry projection
    assert s.vertex_group_mass == pin.name and co.vertex_group_object_collisions == ex.name
    cloth.point_cache.frame_start = 1; cloth.point_cache.frame_end = LAST
    if TEST and ARGS.get('self_collision') == '0': co.use_self_collision = False          # diagnosis only
    if TEST and ARGS.get('object_collision') == '0': co.use_collision = False             # diagnosis only
    if TEST and 'gravity' in ARGS: s.effector_weights.gravity = float(ARGS['gravity'])     # diagnosis only
    if TEST and 'impulse_clamp' in ARGS: co.impulse_clamp = co.self_impulse_clamp = float(ARGS['impulse_clamp'])   # diagnosis only
    report['armor'][n].update({'vertices': len(R), 'rigid_pinned': int(R.sum()), 'hanging_goal_0.35': int((~R).sum()),
        'target_change_rigid_mm_max': float(np.linalg.norm(T[:, R] - T0[:, R], axis=2).max() * 1000),
        'target_change_hanging_mm_max': float(np.linalg.norm(T[:, ~R] - T0[:, ~R], axis=2).max() * 1000),
        'settings': {'mass_kg': s.mass * len(R), 'quality': s.quality, 'air_damping': s.air_damping,
                     'tension': s.tension_stiffness, 'compression': s.compression_stiffness, 'shear': s.shear_stiffness,
                     'bending': s.bending_stiffness, 'tension_damping': s.tension_damping, 'shear_damping': s.shear_damping,
                     'bending_damping': s.bending_damping, 'goal_friction': s.goal_friction, 'pin_stiffness': s.pin_stiffness,
                     'wind_weight': s.effector_weights.wind, 'collision_quality': co.collision_quality,
                     'collision_gap_m': co.distance_min, 'self_collision': co.use_self_collision,
                     'self_distance_m': co.self_distance_min, 'collision_collection': co.collection.name}})
    garments[n] = ob; inputs[n] = T
np.savez_compressed(C.W / f'physics_input_{gait}.npz', **inputs)
scene.frame_start = 1; scene.frame_end = LAST
start = 1 + SETTLE * PERIOD; raw = {n: [] for n in garments}; every = {n: [] for n in garments}; t0 = time.time()
for frame in range(1, LAST + 1):
    scene.frame_set(frame); bpy.context.view_layer.update()
    for n, ob in garments.items():
        e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh()
        q = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', q); q = q.reshape(-1, 3)
        M = np.array(e.matrix_world); q = q @ M[:3, :3].T + M[:3, 3]; e.to_mesh_clear()
        assert q.shape == inputs[n][0].shape and np.isfinite(q).all(), ('invalid cloth', n, frame)
        if start <= frame <= END: raw[n].append(q)
        if frame >= PERIOD + 1: every[n].append(q.astype(np.float32))
        dev = float(np.linalg.norm(q - inputs[n][(frame - 1) % 32], axis=1).max())
        report['armor'][n]['max_departure_from_targets_m'] = max(report['armor'][n].get('max_departure_from_targets_m', 0.), dev)
        if TEST: every.setdefault('test|' + n, []).append(q.copy())
        else: assert dev < 1.5, ('cloth exploded', n, frame, dev)
    if (frame - 1) % 32 == 0: print('## R57 bake', gait, frame, 'of', LAST, round(time.time() - t0, 1), 's',
                                    {n.split('_')[1]: round(report['armor'][n]['max_departure_from_targets_m'], 3) for n in garments}, flush=True)
if TEST:
    np.savez_compressed(C.W / f"diag_bake_{gait}{ARGS.get('diag_tag', '')}.npz", **{k: np.array(v) for k, v in every.items() if k.startswith('test|')})
    print('## R57 diagnostic frames saved', TEST, flush=True); sys.exit(0)
data = {n: np.array(v) for n, v in raw.items()}
np.savez_compressed(C.W / f'native_physics_raw_{gait}.npz', **data)
np.savez_compressed(C.W / f'native_physics_all_{gait}.npz', first_frame=PERIOD + 1, **{n: np.array(v) for n, v in every.items()})
for n, q in data.items():
    a = n.split('_')[1]; R = part_override.get(n, part[f'rigid_{a}']); T = inputs[n]
    pin_err = max(float(np.abs(q[k][R] - T[k % 32][R]).max()) for k in range(len(q)))
    report['armor'][n].update({'raw_seam_mm': float(np.linalg.norm(q[-1] - q[0], axis=1).max() * 1000),
                               'raw_seam_hanging_mm': float(np.linalg.norm(q[-1][~R] - q[0][~R], axis=1).max() * 1000),
                               'rigid_vs_rig_max_mm': pin_err * 1000,
                               'max_frame_step_mm': float(np.linalg.norm(np.diff(q, axis=0), axis=2).max() * 1000)})
    ob = garments[n]
    for m in ob.modifiers:
        if m.type in ('CLOTH', 'COLLISION'): m.show_viewport = m.show_render = False
    ob.shape_key_clear(); ob.data.vertices.foreach_set('co', q[0].ravel()); ob.data.update()
report['seconds'] = round(time.time() - t0, 1)
(H / f'bake_{gait}.json').write_text(json.dumps(report, indent=1))
bpy.context.preferences.filepaths.save_version = 0; scene.frame_set(1)
out = C.W / f'Native_Physics_Baked_R57_{gait}.blend'
assert out.resolve() != Path(G['setup']).resolve()
bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
print('## R57 bake done', gait, json.dumps({n: {k: report['armor'][n][k] for k in ('raw_seam_mm', 'raw_seam_hanging_mm', 'rigid_vs_rig_max_mm')} for n in data}), flush=True)
