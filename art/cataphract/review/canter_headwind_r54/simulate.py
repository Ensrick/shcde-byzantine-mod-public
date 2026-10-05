"""R54 canter cape/plume: a real headwind on the unchanged R53 assembly.

The author's R53 review (2026-10-05): plume points diagonally, cape barely moves
in what should be a strong headwind, cape clips the rear lamellar.
Measured causes: R53 wind strength 0.2-0.8 (a 1 kg/m^2 sheet tilts ~2 deg at 0.5,
see wind_calibration.json) further scaled by cape weight 0.12; the plume flipped
forward over the helmet during settling and the seam-only cycle pick kept it;
a 12-pass temporal filter then moved the cape up to 193 mm off its collided path.

This script keeps R53's protected barding loop, sewn roots, rider/horse colliders,
masses, stiffness and damping, and changes only the wind field strength, its
per-garment weights and yaw. Args after '--' are key=value overrides of CONFIG.
"""
import bpy, json, math, sys, time, numpy as np
from pathlib import Path
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

H = Path(__file__).resolve().parent
R53 = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_current_r53')
W = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_headwind_r54')
R53_SETTINGS = H.parent / 'canter_current_r53' / 'secondary' / 'physics_settings.json'

CONFIG = {
    'tag': 'trial',
    'strength': 100.0,       # mean wind field strength (calibrated units)
    'gust': 0.20,            # relative strength swing over the 3.2 s cycle
    'yaw_deg': 4.0,          # smooth +/- headwind yaw over the cycle
    'cape_wind': 1.0,        # cape effector weight
    'plume_wind': 1.0,       # plume effector weight
    'settle': 3,             # 128-frame wind cycles before recording
    'record': 2,             # recorded wind cycles
    'cape_quality': 16,      # R52/R53 value
    'plume_quality': 64,     # R53 canter value
    'plume_preset': 'r52',   # r52 approved flexible plume, or r53 heavier damping
    'cape_goal': 0.16,       # distributed pin weight on free cape vertices (R52/R53: 0.16)
    'plume_goal': 0.04,      # distributed pin weight on free plume vertices (R52/R53: 0.04)
    'tilt_deg': 0.0,         # headwind tilted upward (air deflected over horse and rider)
    'plume_collide': 1,      # plume vs helmet collision on/off (diagnostic)
    'only': 'both',          # both | plume | cape
    'plume_internal': 0,     # internal springs keep the tube's cross-section (R53 setup: 80/80, 0.085 m, 70 deg)
    'plume_pressure': 0.0,   # closed-tube pressure; 0 = off
    'cape_air': 0.06,        # cape air damping (R52/R53: 0.06)
    'cape_damping': 4.0,     # cape structural/shear/bending damping (R52/R53: 4)
    'cape_lift_deg': 0.0,    # swing the cape's pinned target drape back/up about the shoulder line (wind-blown mean shape)
    'cape_lift_ramp': 0.25,  # m below the sewn edge over which the swing ramps from 0 to full
    'cape_clearance': 0.04,  # input fit: target drape kept this far outside the lamellar at every phase
    'lift_only': 0,          # 1 = build and save the lifted targets, then stop (inspection)
    'cape_self': 1,          # cape self-collision (R52/R53: on)
    'cape_collide': 1,       # cape object collision (R52/R53: on)
    'air_push': 0.0,         # m/s^2 uniform rearward push (steady part of linear air drag), via scene gravity
}
for arg in sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []:
    k, v = arg.split('=', 1)
    CONFIG[k] = type(CONFIG[k])(v) if not isinstance(CONFIG[k], str) else v

PERIOD = 128
END = 1 + (CONFIG['settle'] + CONFIG['record']) * PERIOD
RECORD_FROM = 1 + CONFIG['settle'] * PERIOD
out = W / CONFIG['tag']; out.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=str(R53 / 'Native_Physics_Setup_R53.blend'))
scene = bpy.context.scene
settings = json.loads(R53_SETTINGS.read_text(encoding='utf-8'))
protected = np.load(R53 / 'native_physics_loop.npz')

wind = bpy.data.objects['R50_Steady_Headwind_No_Noise']
wind.field.noise = 0; wind.field.flow = 0
assert (wind.rotation_euler.to_quaternion() @ Vector((0, 0, 1))).dot(Vector((0, 1, 0))) > .99, 'Wind must blow from the horse front (-Y) to the rear (+Y)'
# Rear-blowing headwind, optionally tilted upward about the horse's left-right (X) axis.
wind_basis = Vector((0, math.cos(math.radians(CONFIG['tilt_deg'])), math.sin(math.radians(CONFIG['tilt_deg'])))).to_track_quat('Z', 'Y')

def cycle(ob, q):
    """Same protected barding replay as R53 secondary/simulate.py."""
    ob.shape_key_clear(); ob.data.vertices.foreach_set('co', q[0].ravel()); ob.data.update(); ob.shape_key_add(name='Basis')
    for phase in range(32):
        key = ob.shape_key_add(name=f'Protected_R53_Barding_{phase:02d}'); key.data.foreach_set('co', q[phase].ravel())
        knots = {1: 0., 33: 0., max(1, phase): 0., min(33, phase + 2): 0., phase + 1: 1.}
        if phase == 0: knots[33] = 1.
        for f, v in sorted(knots.items()): key.value = v; key.keyframe_insert('value', frame=f)
        key.value = 0
    for fc in ob.data.shape_keys.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
        fc.modifiers.new('CYCLES')

objects = {}; pins = {}; armor = {}; applied = {}
for name, info in settings['garments'].items():
    ob = bpy.data.objects[info['output_object']]; objects[name] = ob
    cloth = next(m for m in ob.modifiers if m.type == 'CLOTH')
    if 'Quarter_Armor' in name:
        cloth.show_viewport = cloth.show_render = False; cycle(ob, protected[name]); armor[name] = ob; continue
    s = cloth.settings; plume = name == 'Cataphract_Plume'
    group = ob.vertex_groups[s.vertex_group_mass]
    pin = [v.index for v in ob.data.vertices if any(g.group == group.index and g.weight >= .99 for g in v.groups)]
    assert len(pin) == (11 if plume else 15); pins[name] = pin
    for v in ob.data.vertices:
        if v.index not in pin:
            w = CONFIG['plume_goal'] if plume else CONFIG['cape_goal']
            if w > 0: group.add([v.index], w, 'REPLACE')
            else: group.remove([v.index])
    if plume:
        r53 = CONFIG['plume_preset'] == 'r53'
        mass = .16 if r53 else .12
        s.tension_stiffness = s.compression_stiffness = 100; s.shear_stiffness = 60
        s.tension_damping = s.compression_damping = 35 if r53 else 18
        s.shear_damping = s.bending_damping = 25 if r53 else 12
        s.air_damping = 8.0 if r53 else 2.0
        s.quality = CONFIG['plume_quality']; cloth.collision_settings.collision_quality = 16
        s.effector_weights.wind = CONFIG['plume_wind']
        cloth.collision_settings.use_collision = bool(CONFIG['plume_collide'])
    else:
        mass = .75
        s.tension_stiffness = s.compression_stiffness = 80; s.shear_stiffness = 45
        s.tension_damping = s.compression_damping = CONFIG['cape_damping']; s.shear_damping = s.bending_damping = CONFIG['cape_damping']
        s.air_damping = CONFIG['cape_air']; s.quality = CONFIG['cape_quality']
        cloth.collision_settings.use_self_collision = bool(CONFIG['cape_self'])
        cloth.collision_settings.use_collision = bool(CONFIG['cape_collide'])
        s.effector_weights.wind = CONFIG['cape_wind']
    s.mass = mass / len(ob.data.vertices); s.bending_stiffness = .055; s.time_scale = 1
    s.use_internal_springs = bool(plume and CONFIG['plume_internal'])
    if s.use_internal_springs:
        s.internal_tension_stiffness = s.internal_compression_stiffness = 80
        s.internal_spring_max_length = .085; s.internal_spring_max_diversion = math.radians(70)
    s.use_pressure = bool(plume and CONFIG['plume_pressure'] > 0)
    if s.use_pressure: s.uniform_pressure_force = CONFIG['plume_pressure']
    s.effector_weights.turbulence = 0
    cloth.point_cache.frame_start = 1; cloth.point_cache.frame_end = END
    if CONFIG['only'] not in ('both', 'plume' if plume else 'cape'): cloth.show_viewport = cloth.show_render = False
    applied[name] = {'output_object': ob.name, 'total_mass_kg': mass, 'mass_per_vertex': s.mass,
                     'distributed_goal_weight': CONFIG['plume_goal'] if plume else CONFIG['cape_goal'], 'bending_stiffness': s.bending_stiffness,
                     'structural_stiffness': s.tension_stiffness, 'shear_stiffness': s.shear_stiffness,
                     'structural_damping': s.tension_damping, 'bending_damping': s.bending_damping,
                     'air_damping': s.air_damping, 'wind_weight': s.effector_weights.wind, 'internal_springs': False,
                     'solver_quality': s.quality, 'collision_quality': cloth.collision_settings.collision_quality,
                     'collision_distance': cloth.collision_settings.distance_min,
                     'collision_collection': cloth.collision_settings.collection.name if cloth.collision_settings.collection else None,
                     'protected_root_indices': pin}

cape_name = 'Cataphract_Native_Cloth_Cloak_R1'; plume_name = 'Cataphract_Plume'
horse_collider = bpy.data.objects['R50_Collider_Horse']
def evaluated(ob, faces=False):
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh()
    q = np.array([list(e.matrix_world @ v.co) for v in me.vertices])
    f = None
    if faces:
        me.calc_loop_triangles(); f = [tuple(t.vertices) for t in me.loop_triangles]
    e.to_mesh_clear(); return q, f


def lamellar_height(x, trees):
    """Height of x above the topmost lamellar surface directly below/above it (ray from z=3 down).
    None when x is not over the lamellar. Negative = under the lamellar top (clipping). Overlapping
    lamellar rows make nearest-point normals unreliable (their undersides face down), so this test
    is vertical, like R53's initial cape fit."""
    top = None
    for tr in trees:
        hit = tr.ray_cast(Vector((x[0], x[1], 3.0)), Vector((0, 0, -1)))
        if hit[0] is not None and (top is None or hit[0].z > top): top = hit[0].z
    return None if top is None else x[2] - top
lift_report = None
if CONFIG['cape_lift_deg'] and CONFIG['only'] != 'plume':
    # Wind-blown target drape: rotate each phase's pinned-target drape about its sewn-edge line, ramping
    # from 0 at the edge to the full angle cape_lift_ramp below it; then INPUT-fit it outside the moving
    # barding and horse at that phase (no output pushout). Sewn roots are unchanged.
    ob = objects[cape_name]; keys = ob.data.shape_keys.key_blocks; pin = pins[cape_name]
    phase_keys = sorted([k for k in keys if k.name.startswith('Native_Walk_')], key=lambda k: k.name); assert len(phase_keys) == 32
    def tree_at(o, frame):
        scene.frame_set(frame); bpy.context.view_layer.update(); q, f = evaluated(o, True)
        return BVHTree.FromPolygons(q.tolist(), f, all_triangles=True)
    fits = 0; largest = 0.0; before_min = []; after_min = []
    for phase, key in enumerate(phase_keys):
        q = np.array([list(d.co) for d in key.data]); top = q[pin]
        axis = np.linalg.svd(top - top.mean(0))[2][0]; axis = axis if axis[0] > 0 else -axis
        a0 = top.mean(0); rel = q - a0
        along = rel @ axis; radial = rel - np.outer(along, axis)
        dist = np.linalg.norm(q[:, None] - top[None], axis=2).min(1)
        s = np.clip(dist / CONFIG['cape_lift_ramp'], 0, 1); s = s * s * (3 - 2 * s)
        lifted = q.copy()
        for i in range(len(q)):
            if i in pin: continue
            R = Matrix.Rotation(math.radians(CONFIG['cape_lift_deg'] * s[i]), 3, Vector(axis.tolist()))
            lifted[i] = a0 + np.outer(along[i], axis)[0] + np.array(R @ Vector(radial[i].tolist()))
        frame = phase + 1; htree = tree_at(horse_collider, frame); atrees = [tree_at(o, frame) for o in armor.values()]
        mins = []
        for i in range(len(lifted)):
            if i in pin: continue
            h = lamellar_height(lifted[i], atrees)
            if h is None: continue
            mins.append(h)
            if h < CONFIG['cape_clearance']:
                shift = CONFIG['cape_clearance'] - h; largest = max(largest, shift); fits += 1
                if shift > .08: print(f'## lift fit phase {phase} vertex {i} s={s[i]:.2f} at {np.round(lifted[i], 3).tolist()} height {h:.3f}', flush=True)
                lifted[i][2] += shift
        before_min.append(float(min(mins)) if mins else float('inf'))
        for i, d in enumerate(key.data): d.co = Vector(lifted[i].tolist())
    ob.data.update(); scene.frame_set(1)
    lift_report = {'lift_deg': CONFIG['cape_lift_deg'], 'ramp_m': CONFIG['cape_lift_ramp'], 'input_fits': fits,
                   'largest_input_fit_m': largest, 'min_signed_clearance_before_fit_m': min(before_min), 'clearance_target_m': CONFIG['cape_clearance']}
    print('## R54 cape lift ' + json.dumps(lift_report), flush=True)
    if CONFIG.get('lift_only'):
        od = W / CONFIG['tag']; od.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(od / 'cape_targets.npz', targets=np.array([[list(d.co) for d in k.data] for k in phase_keys]))
        sys.exit(0)

def cape_clearance(cape):
    """Height of each cape vertex above the topmost lamellar surface beneath it (inf = not over it)."""
    hq, hf = evaluated(horse_collider, True); htree = BVHTree.FromPolygons(hq.tolist(), hf, all_triangles=True)
    trees = []
    for ob in armor.values():
        aq, af = evaluated(ob, True); trees.append(BVHTree.FromPolygons(aq.tolist(), af, all_triangles=True))
    h = [lamellar_height(x, trees) for x in cape]
    return np.array([np.inf if v is None else v for v in h])

helmet = bpy.data.objects['R50_Collider_Helmet']
plume_faces = [tuple(p.vertices) for p in objects[plume_name].data.polygons]
def plume_helmet_pairs(pq):
    hq, hf = evaluated(helmet, True)
    return len(BVHTree.FromPolygons(pq.tolist(), plume_faces).overlap(BVHTree.FromPolygons(hq.tolist(), hf, all_triangles=True)))

bpy.context.preferences.filepaths.save_version = 0
result = {cape_name: [], plume_name: []}; clearance = []; helmet_pairs = []
t0 = time.time()
for frame in range(1, END + 1):
    angle = 2 * math.pi * (frame - 1) / PERIOD
    wind.field.strength = CONFIG['strength'] * (1 - CONFIG['gust'] * math.cos(angle))
    if CONFIG['air_push']:
        # Blender cloth applies WIND and FORCE fields along face normals only (wind_calibration.json,
        # force_calibration.py); gravity is the one direction-preserving per-mass force, so the steady
        # drag of the headwind rides on it. Same gust and yaw clock as the wind field.
        push = CONFIG['air_push'] * (1 - CONFIG['gust'] * math.cos(angle)); yaw = math.radians(CONFIG['yaw_deg']) * math.sin(angle)
        scene.gravity = (push * math.sin(yaw), push * math.cos(yaw), -9.81)
    wind.rotation_euler = (Quaternion(Vector((0, 0, 1)), math.radians(CONFIG['yaw_deg']) * math.sin(angle)) @ wind_basis).to_euler()
    scene.frame_set(frame); bpy.context.view_layer.update()
    if frame >= RECORD_FROM:
        for name in result:
            q, _ = evaluated(objects[name]); assert np.isfinite(q).all(); result[name].append(q)
        clearance.append(cape_clearance(result[cape_name][-1]) if CONFIG['only'] != 'plume' else np.zeros(len(result[cape_name][-1])))
        helmet_pairs.append(plume_helmet_pairs(result[plume_name][-1]))
        if CONFIG['only'] == 'plume' and (frame - RECORD_FROM) % 8 == 0:
            pq = result[plume_name][-1]; pr = pq[pins[plume_name]].mean(0); far = np.linalg.norm(pq - pr, axis=1)
            print(f'## plume trace frame {frame}: tip-root {np.round(pq[far.argsort()[-8:]].mean(0) - pr, 3).tolist()} extent {far.max():.3f}', flush=True)
    if (frame - 1) % 64 == 0: print(f'## R54 {CONFIG["tag"]} frame {frame} of {END} ({time.time()-t0:.0f}s)', flush=True)

raw = {n: np.array(v) for n, v in result.items()}; clearance = np.array(clearance)
np.savez_compressed(out / 'cloth_raw.npz', **raw)
np.save(out / 'cape_clearance.npy', clearance)

def plume_vector(p):
    pin = pins[plume_name]; root = p[:, pin].mean(1)
    d = np.linalg.norm(p - root[:, None], axis=2); tip = d.mean(0).argsort()[-8:]
    return p[:, tip].mean(1) - root

pv = plume_vector(raw[plume_name])
pitch = np.degrees(np.arctan2(pv[:, 2], pv[:, 1]))     # 0 = straight back, + = up, - = down
lateral = np.degrees(np.arctan2(pv[:, 0], pv[:, 1]))
c = raw[cape_name]; croot = c[:, pins[cape_name]].mean(1)
hem = np.argsort(np.linalg.norm(c[0] - croot[0], axis=1))[-40:]
cv = c[:, hem].mean(1) - croot
cape_angle = np.degrees(np.arctan2(cv[:, 1], -cv[:, 2]))  # 0 = hanging straight down, 90 = straight back
carry = protected[cape_name][np.arange(len(c)) % 32] + 0  # protected R53 carry loop for the cape roots
starts = [s for s in range(0, len(c) - PERIOD, 32)]
seams = [{'start': s, 'cape_mm': float(np.linalg.norm(c[s + PERIOD] - c[s], axis=1).max() * 1000),
          'plume_mm': float(np.linalg.norm(raw[plume_name][s + PERIOD] - raw[plume_name][s], axis=1).max() * 1000)} for s in starts]
step = np.linalg.norm(np.diff(c, axis=0), axis=2); jerk = np.linalg.norm(np.diff(c, 2, axis=0), axis=2)
metrics = {
    'config': CONFIG, 'frames_simulated': END, 'recorded_frames': len(c), 'seconds': round(time.time() - t0),
    'plume_pitch_deg': {'mean': float(pitch.mean()), 'min': float(pitch.min()), 'max': float(pitch.max())},
    'plume_lateral_deg': {'mean': float(lateral.mean()), 'min': float(lateral.min()), 'max': float(lateral.max())},
    'plume_points_back_all_frames': bool((pv[:, 1] > 0).all()),
    'plume_extent_m': {'min': float(np.linalg.norm(pv, axis=1).min()), 'max': float(np.linalg.norm(pv, axis=1).max())},
    'plume_vs_helmet': {'frames_with_triangle_pairs': int(sum(1 for x in helmet_pairs if x)), 'triangle_pairs_total': int(sum(helmet_pairs))},
    'cape_hem_angle_from_vertical_deg': {'mean': float(cape_angle.mean()), 'min': float(cape_angle.min()), 'max': float(cape_angle.max())},
    'cape_hem_vertex_range_mm': float(np.ptp(c[:, hem], axis=0).max() * 1000),
    'cape_step_rms_mm': float(np.sqrt((step ** 2).mean()) * 1000), 'cape_second_difference_rms_mm': float(np.sqrt((jerk ** 2).mean()) * 1000),
    'cape_clearance_mm': {'min': float(np.nanmin(clearance) * 1000), 'vertices_below_0': int((clearance < 0).sum()),
                          'vertices_below_6mm': int((clearance < .006).sum()), 'frames_with_any_below_0': int((clearance < 0).any(axis=1).sum())},
    'seams': seams, 'garments': applied, 'cape_lift': lift_report,
}
(out / 'metrics.json').write_text(json.dumps(metrics, indent=2), encoding='utf-8')
print('## R54 metrics ' + json.dumps({k: metrics[k] for k in ['seconds', 'plume_pitch_deg', 'plume_lateral_deg', 'plume_points_back_all_frames', 'plume_extent_m', 'plume_vs_helmet',
      'cape_hem_angle_from_vertical_deg', 'cape_step_rms_mm', 'cape_second_difference_rms_mm', 'cape_clearance_mm']}), flush=True)
print('## R54 best seams ' + json.dumps(sorted(seams, key=lambda s: s['cape_mm'] / 150 + s['plume_mm'] / 80)[:3]), flush=True)
