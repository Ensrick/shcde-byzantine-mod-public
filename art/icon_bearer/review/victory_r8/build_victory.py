"""R8: a little more effort in the same synchronized complete two-pump cheer.

Current accepted rig/geometry/grips are immutable. This is an equipped motion
adaptation, not the raw KayKit adapter: legs stay in the approved planted idle,
left arm transports its standard as one chain, and hand/finger local poses stay
unchanged. Fresh cloth is a separate stage; no sprites or runtime writes.
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'art/icon_bearer'))
import ib_common as ib

ap = argparse.ArgumentParser()
ap.add_argument('--source', required=True)
ap.add_argument('--out', required=True)
ap.add_argument('--raise-extra', type=float, default=0)
ap.add_argument('--method', choices=('raw_directions', 'native_targets'), default='native_targets')
args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:])
SOURCE, OUT = Path(args.source), Path(args.out)
DONOR = ROOT / 'art/reference_workflow/sources/kaykit_adventurers_1_0/Knight.glb'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(SOURCE) == '8bd16e62ba120ec6c61fb2118fc8d3b14308f9ba34b4b79208588dc383032d53'
assert sha(DONOR) == '60428e3abc09ba83e595d256e3af8c5c976b46cdae599f0802fc82b4a3445168'
OUT.mkdir(parents=True, exist_ok=True)
BODY = OUT / (OUT.name + '_INPUT.blend')
assert not BODY.exists(), 'Use a fresh versioned output; never replace a review.'
bpy.ops.wm.open_mainfile(filepath=str(SOURCE), load_ui=False)
sc = bpy.context.scene
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
for o in bpy.data.objects:
    for m in o.modifiers:
        if m.type == 'CLOTH':
            m.show_viewport = m.show_render = False
def frame(f):
    sc.frame_set(math.floor(f), subframe=f % 1)
    bpy.context.view_layer.update()
def play(r, act):
    ib.b1.ac.play(r, act)
def snapshot():
    return {n: pb.matrix_basis.copy() for n, pb in rig.pose.bones.items()}
def set_pose(bases):
    for n, pb in rig.pose.bones.items():
        pb.matrix_basis = bases[n]
    bpy.context.view_layer.update()
play(rig, bpy.data.actions['IB_R82_Restrained_Forearm_Roll'])
frame(1)
start = snapshot()
chest0 = (rig.matrix_world @ rig.pose.bones['spine_03'].matrix).copy()
fast_names = ['IB_Mantle_Clasp', 'IB_Mantle_Fastening_-1', 'IB_Mantle_Fastening_1']
fast0 = {n: bpy.data.objects[n].matrix_world.copy() for n in fast_names}
protected_props = {n: bpy.data.objects[n].matrix_basis.copy() for n in ('IB_Spathion', 'IB_R64_Standard_Palm_Socket')}
rest = {b.name: np.array(b.matrix_local).tolist() for b in rig.data.bones}
geometry = {o.name: hashlib.sha256(np.array([v.co[:] for v in o.data.vertices], dtype='<f4').tobytes()).hexdigest()
            for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render}
play(rig, bpy.data.actions['IB_Alert_Vertical_R48'])
frame(1)
base = snapshot()
base_world = {n: pb.matrix.copy() for n, pb in rig.pose.bones.items()}
fingers = [n for n in base if any(n.startswith(p) for p in ('thumb', 'index', 'middle', 'ring', 'pinky'))]
before_o, before_a = set(bpy.data.objects), set(bpy.data.actions)
bpy.ops.import_scene.gltf(filepath=str(DONOR))
imported = set(bpy.data.objects) - before_o
src = next(o for o in imported if o.type == 'ARMATURE')
act = next(a for a in set(bpy.data.actions) - before_a if a.name == 'Cheer')
play(src, act)
assert abs(src.matrix_world.to_quaternion().dot(rig.matrix_world.to_quaternion())) > .9999
donors = []
for f in range(51):
    frame(f)
    donors.append({n: pb.matrix.copy() for n, pb in src.pose.bones.items()})
donor_rest = {n: b.matrix_local.copy() for n, b in src.data.bones.items()}
donor_rows = [{'f': f, 'shoulder': list(p['upperarm.r'].translation),
               'elbow': list(p['lowerarm.r'].translation), 'wrist': list(p['hand.r'].translation)}
              for f, p in enumerate(donors)]
for o in imported:
    bpy.data.objects.remove(o, do_unlink=True)
rig.animation_data.action = None
for n in fast_names:
    bpy.data.objects[n].animation_data_clear()
    bpy.data.objects[n].rotation_mode = 'QUATERNION'
PFX = OUT.name.replace('icon_bearer_', 'IB_').title().replace('_', '') + '_'
LEAD, SETTLE, DURATION, HOLD = 24, 60, 90, 90
A0, A1 = 1 + LEAD + SETTLE, 1 + LEAD + SETTLE + DURATION
END = A1 + HOLD
smooth = lambda u: (lambda x: x*x*x*(10-15*x+6*x*x))(max(0, min(1, u)))
# Keep the complete source entry/two pumps/recovery. Fast upward accents,
# a deeper middle dip and a longer lowering phase replace the uniform clock.
# Monotone Hermite time preserves C1 continuity at all retiming knots.
knots = [(0,0),(16,10),(34,20),(48,30),(90,50)]
secants = [(b[1]-a[1])/(b[0]-a[0]) for a,b in zip(knots,knots[1:])]
slopes = [secants[0]] + [2*a*b/(a+b) for a,b in zip(secants,secants[1:])] + [secants[-1]]
def source_time(k):
    i = next((j for j in range(len(knots)-1) if k <= knots[j+1][0]), len(knots)-2)
    x0,y0=knots[i];x1,y1=knots[i+1];h=x1-x0;t=(k-x0)/h
    return (2*t**3-3*t**2+1)*y0 + (t**3-2*t**2+t)*h*slopes[i] + (-2*t**3+3*t**2)*y1 + (t**3-t**2)*h*slopes[i+1]
keys, fkeys, last = {}, {n: {} for n in fast_names}, {}
rows = []
def put(f):
    for n, pb in rig.pose.bones.items():
        pb.rotation_mode = 'QUATERNION'
        q = pb.rotation_quaternion.copy().normalized()
        if n in last:
            q.make_compatible(last[n])
        last[n] = q.copy()
        for field, vv in (('rotation_quaternion', q), ('location', pb.location), ('scale', pb.scale)):
            for j, v in enumerate(vv):
                keys.setdefault((f'pose.bones["{n}"].{field}', j), []).extend((f, float(v)))
    D = (rig.matrix_world @ rig.pose.bones['spine_03'].matrix) @ chest0.inverted()
    for n in fast_names:
        o = bpy.data.objects[n]
        o.matrix_world = D @ fast0[n]
        for field in ('location', 'rotation_quaternion', 'scale'):
            for j, v in enumerate(getattr(o, field)):
                fkeys[n].setdefault((field, j), []).extend((f, float(v)))
def transport(n, axis, angle):
    pb = rig.pose.bones[n]
    pivot = pb.head.copy()
    pb.matrix = Matrix.Translation(pivot) @ Matrix.Rotation(angle, 4, axis) @ Matrix.Translation(-pivot) @ pb.matrix
    bpy.context.view_layer.update()
def aim(n, target):
    pb = rig.pose.bones[n]
    pivot = pb.head.copy()
    q = (pb.tail-pivot).rotation_difference(target-pivot)
    pb.matrix = Matrix.Translation(pivot) @ q.to_matrix().to_4x4() @ Matrix.Translation(-pivot) @ pb.matrix
    bpy.context.view_layer.update()
def native_arm(wrist_world, height):
    u, l, h = (rig.pose.bones[n] for n in ('upperarm_r', 'lowerarm_r', 'hand_r'))
    s, e, w = u.head.copy(), l.head.copy(), h.head.copy()
    target = rig.matrix_world.inverted() @ wrist_world
    a, b, d = (e-s).length, (w-e).length, (target-s).length
    assert abs(a-b)+.001 < d < a+b-.002, ('unreachable wrist', d, a, b)
    line = (target-s).normalized()
    # Anatomically outboard/down elbow guide, independent of the changing reach
    # direction. No limb scaling, wrist/finger edits or elbow-plane branch switch.
    pole = (e-s).normalized().lerp(Vector((-1, .08, -.35)).normalized(), min(1, height))
    bend = (pole-line*pole.dot(line)).normalized()
    along = (a*a+d*d-b*b)/(2*d)
    elbow = s + along*line + math.sqrt(max(0, a*a-along*along))*bend
    aim('upperarm_r', elbow)
    aim('lowerarm_r', target)
    assert (h.head-target).length < .0001
for f in range(1, END + 1):
    if f < 1 + LEAD:
        t = smooth((f-1)/LEAD)
        set_pose({n: Matrix.LocRotScale(start[n].to_translation().lerp(base[n].to_translation(), t),
                  start[n].to_quaternion().slerp(base[n].to_quaternion(), t), start[n].to_scale().lerp(base[n].to_scale(), t)) for n in base})
    else:
        set_pose(base)
    if A0 <= f <= A1:
        k = f-A0
        # The complete source contains two pumps (source10/source30), not one.
        # Retiming its entire entry/gesture/recovery produces exactly two raises.
        time = source_time(k)
        phase, frac = min(49, math.floor(time)), time-min(49, math.floor(time))
        p = {n: Matrix.LocRotScale(donors[phase][n].translation.lerp(donors[phase+1][n].translation, frac),
                     donors[phase][n].to_quaternion().slerp(donors[phase+1][n].to_quaternion(), frac),
                     donors[phase][n].to_scale().lerp(donors[phase+1][n].to_scale(), frac)) for n in donors[0]}
        env = smooth(time/6) * (1-smooth((time-44)/6))
        height = max(0, (p['hand.r'].translation.z-donors[0]['hand.r'].translation.z) / (max(v['hand.r'].translation.z for v in donors)-donors[0]['hand.r'].translation.z))
        # Deeper lowering between the two raises; the hands use this SAME pulse.
        # No alternating left-wave clock. The peak phases remain source10/source30.
        if 10 < time < 30:
            height -= .24 * math.sin(math.pi*(time-10)/20)**2
        height = max(0, min(1, height))
        pulse = height*height
        # Stronger coordinated chest/head contribution from the same donor.
        # Native pelvis/soles stay planted; no floating whole-body translation.
        for target, source, strength in [('spine_03', 'chest', .78), ('Head', 'head', .48)]:
            d = p[source].to_quaternion() @ donors[0][source].to_quaternion().inverted()
            q = Quaternion().slerp(d, env*strength)
            transport(target, q.axis, q.angle)
        transport('spine_01', Vector((1,0,0)), math.radians(3.5)*pulse)
        transport('spine_02', Vector((0,1,0)), math.radians(-2.0)*pulse)
        # Absolute donor anatomical directions (rigs share their world frame), fitted
        # into fixed-length target joints. The palm and fingers retain the approved pose.
        if args.method == 'raw_directions':
            for target, source in [('upperarm_r', 'upperarm.r'), ('lowerarm_r', 'lowerarm.r')]:
                pb = rig.pose.bones[target]
                neutral = pb.matrix.copy()
                q = p[source].to_quaternion() @ donor_rest[source].to_quaternion().inverted() @ pb.bone.matrix_local.to_quaternion()
                pb.matrix = Matrix.LocRotScale(pb.head.copy(), neutral.to_quaternion().slerp(q, env), neutral.to_scale())
                bpy.context.view_layer.update()
        else:
            wrist0 = rig.matrix_world @ base_world['hand_r'].translation
            # Fixed-length native arm follows the donor's full two-pump height
            # curve. Adult equipment adaptation: lift beside the head, blade up,
            # rather than accepting the cartoon rig's across-chest grasp.
            native_arm(wrist0 + Vector((-.12, -.12, .64))*height, height)
        if args.raise_extra:
            transport('upperarm_r', Vector((0, 1, 0)), math.radians(args.raise_extra)*env)
        # A modest side-to-side wave transports the whole supporting arm and pole;
        # the socket stays unchanged instead of sliding the standard through the fist.
        # Sword and standard are driven together, including the inter-pump dip.
        # Outward-only tilt protects the approved pole-floor baseline.
        # The shoulder follows the moving chest, but its arm direction must use
        # the shared WORLD pulse. Inherited donor chest rotation otherwise shifts
        # the standard's visible peaks away from the sword's peaks (R6 RED).
        upper = rig.pose.bones['upperarm_l']
        shared_rotation = Matrix.Rotation(math.radians(5.0)*pulse,4,Vector((1,0,0))) @ Matrix.Rotation(math.radians(-15.5)*pulse,4,Vector((0,1,0)))
        upper.matrix = Matrix.LocRotScale(upper.head.copy(), (shared_rotation @ base_world['upperarm_l']).to_quaternion(), base_world['upperarm_l'].to_scale())
        bpy.context.view_layer.update()
    put(f)
    if A0 <= f <= A1:
        rows.append({'frame': f, 'right_hand': list((rig.matrix_world @ rig.pose.bones['hand_r'].matrix).translation),
                     'sword_tip': list(bpy.data.objects['IB_Spathion'].matrix_world @ Vector((0, 0, max(v.co.z for v in bpy.data.objects['IB_Spathion'].data.vertices)))),
                     'standard_axis': list(bpy.data.objects['IB_Icon_Standard'].matrix_world.col[2].xyz.normalized()),
                     'elbow_angle': math.degrees((rig.pose.bones['upperarm_r'].head-rig.pose.bones['lowerarm_r'].head).angle(rig.pose.bones['hand_r'].head-rig.pose.bones['lowerarm_r'].head)),
                     'source_time': time, 'shared_raise_pulse': pulse})
new = ib.b1.ac.write_keys(PFX + 'Sword_Raises_Banner_Wave', rig, keys)
new.use_fake_user = True
for n in fast_names:
    ib.b1.ac.write_keys(PFX+n, bpy.data.objects[n], fkeys[n]).use_fake_user = True
assert protected_props == {n: bpy.data.objects[n].matrix_basis for n in protected_props}
assert rest == {b.name: np.array(b.matrix_local).tolist() for b in rig.data.bones}
assert geometry == {n: hashlib.sha256(np.array([v.co[:] for v in bpy.data.objects[n].data.vertices], dtype='<f4').tobytes()).hexdigest() for n in geometry}
sc.frame_start, sc.frame_end, sc.render.fps = A0, A1, 30
frame(A0)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(BODY), compress=True)
rep = {'stage': 'body', 'stem': OUT.name, 'prefix': PFX, 'source_scene': SOURCE.name, 'source_sha256': sha(SOURCE),
       'body_file': BODY.name, 'body_sha256': sha(BODY), 'action': new.name, 'oneshot': True,
       'protected_geometry': geometry, 'protected_rest': rest, 'protected_fingers': {n: np.array(base[n]).tolist() for n in fingers},
       'protected_props': {n: np.array(m).tolist() for n, m in protected_props.items()},
       'frames': {'lead_in': [1,A0], 'walk': [A0, END], 'cycle_frames': 0, 'cycles': 1, 'fps': 30,
                  'review': [A0,A1], 'action': [A0,A1], 'phase_frames': [A0+DURATION*i/23 for i in range(24)]},
       'donor': {'file': DONOR.relative_to(ROOT).as_posix(), 'sha256': sha(DONOR), 'action':'Cheer', 'frames':[0,50],
                  'license':'CC0-1.0', 'audition':'art/reference_workflow/cases/icon-bearer-cheer-donor-20261007',
                  'method':args.method, 'description':'Local R5 correction: complete human two-pump cheer, nonuniform C1 retiming, deeper intermediate dip, both arms driven by one raise pulse, stronger donor chest/head motion, protected native palms/fingers/feet. No raw direct transfer.'},
       'recipe_sha256': sha(Path(__file__)),
       'correction': {'baseline':'art/icon_bearer/review/victory_r6/CURRENT.json', 'baseline_scene_sha256':'06a336f4fa73cf26c52f387c3fefdfa3fc0b92fb3394ab7d4372fe7687f8f972',
                      'author_words':['The banner has some strange physics thing, try again, with more natural movement','A little bit more effortful movement'],
                      'retiming_knots':knots, 'standard_outward_peak_degrees':15.5, 'standard_foreaft_peak_degrees':5.0,
                      'shared_pulse_source_peaks':[10,30], 'extra_spine_degrees':[3.5,-2.0]},
       'rows': rows, 'donor_right_arm': donor_rows,
       'limits': ['Body-only candidate; fresh native cloth and equipped contact/visual review remain.', 'No game/export changes. Author review pending.']}
(OUT/'body_receipt.json').write_text(json.dumps(rep,indent=1),encoding='utf-8')
assert sha(SOURCE) == '8bd16e62ba120ec6c61fb2118fc8d3b14308f9ba34b4b79208588dc383032d53'
print('## victory body', new.name, rep['body_sha256'], flush=True)
