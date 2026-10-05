"""Exercise real native Lord controls in memory; never save the source scene."""
from pathlib import Path
import bpy, sys, json, math, hashlib, copy
from mathutils import Matrix
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from guard import NativeGuard, MotionRejected, equipped_observation
expected = 'a7f336b6be788820a598e0315931a85527bd49c6645b90b2b79ac5df18dc7511'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(bpy.data.filepath) == expected
rigs = [o for o in bpy.data.objects if o.type == 'ARMATURE' and o.pose.bones.get('LORD_R7_Shoulder')]
assert len(rigs) == 1
rig = rigs[0]
bpy.context.scene.frame_set(96)
bpy.context.view_layer.update()
guard = NativeGuard(rig)
guard.structural()
rows = [{'name': 'protected native entry structural checks', 'passed': True,
         'note': 'Structural subset, not source armor clearance or naturalness approval'}]

def rejected(name, mutate, restore, check=None):
    try:
        mutate()
        (check or guard.structural)()
    except MotionRejected as e:
        rows.append({'name': name, 'passed': True, 'rejection': str(e)})
    else:
        raise AssertionError('Failed to reject: '+name)
    finally:
        restore()

p = rig.pose.bones['LORD_R7_Shoulder']
c = next(c for c in p.constraints if c.type == 'LIMIT_ROTATION')
old = c.max_x
rejected('limit widening', lambda: setattr(c, 'max_x', math.pi), lambda: setattr(c, 'max_x', old))
rejected('reinitialization cannot legitimize wider limits', lambda: setattr(c, 'max_x', math.pi),
         lambda: setattr(c, 'max_x', old), lambda: NativeGuard(rig))
rejected('limit muting', lambda: setattr(c, 'mute', True), lambda: setattr(c, 'mute', False))
rejected('limit influence bypass', lambda: setattr(c, 'influence', .5), lambda: setattr(c, 'influence', 1))
old = p.rotation_euler.copy()
rejected('raw angle outside range', lambda: setattr(p, 'rotation_euler', (4, 0, 0)),
         lambda: setattr(p, 'rotation_euler', old))
rejected('limb stretch', lambda: setattr(p, 'scale', (1.1, 1, 1)), lambda: setattr(p, 'scale', (1, 1, 1)))
rejected('joint translation', lambda: setattr(p, 'location', (.05, 0, 0)), lambda: setattr(p, 'location', (0, 0, 0)))
digit = rig.pose.bones[next(iter(guard.digits))]
digit_original = digit.matrix_basis.copy()
rejected('finger deformation', lambda: setattr(digit, 'matrix_basis', digit_original @ Matrix.Rotation(.7, 4, 'X')),
         lambda: setattr(digit, 'matrix_basis', digit_original))
previous = guard.pose()
new = old.copy(); new.x += math.radians(6)
rejected('quarter-frame arm jump', lambda: setattr(p, 'rotation_euler', new),
         lambda: setattr(p, 'rotation_euler', old), lambda: guard.structural(previous, .25))
guard.structural()

# Synthetic negative fixtures test fail-closed plumbing; they are not proof that
# these physical observations have been produced by a candidate surface audit.
arm = {'profiles': {'signed_elbow_flex_deg': 80, 'elbow_plane_residual': 0,
                    'actual_glove_to_forearm_deg': 10, 'upperarm_from_down_deg': 80,
                    'elbow_outside_m': .1, 'elbow_forward_m': .2}, 'grip_roll_delta_deg': 0,
       'palm_error_mm': 0, 'shaft_channel_deg': 5, 'source_channel_limit_deg': 10,
       'regions': {n: {'triangles': 100, 'visible_evaluated': True,
                       'surface_pairs': 0, 'containment_clear': True}
                   for n in ('upper_arm', 'forearm', 'bracer', 'hand')}}
for name, edit in [
    ('backwards elbow', lambda a: a['profiles'].update(signed_elbow_flex_deg=-20)),
    ('sideways elbow', lambda a: a['profiles'].update(elbow_plane_residual=.1)),
    ('excess wrist bend', lambda a: a['profiles'].update(actual_glove_to_forearm_deg=55)),
    ('extraordinary shoulder elevation', lambda a: a['profiles'].update(upperarm_from_down_deg=175)),
    ('elbow buried behind body', lambda a: a['profiles'].update(elbow_forward_m=-.2)),
    ('grip reversal', lambda a: a.update(grip_roll_delta_deg=-165)),
    ('upper-arm penetration', lambda a: a['regions']['upper_arm'].update(surface_pairs=44)),
    ('hidden collision mesh', lambda a: a['regions']['bracer'].update(visible_evaluated=False)),
    ('empty collision selection', lambda a: a['regions']['hand'].update(triangles=0)),
    ('missing containment evidence', lambda a: a['regions']['forearm'].pop('containment_clear')),
]:
    observation = {'l': copy.deepcopy(arm), 'r': copy.deepcopy(arm)}
    edit(observation['l'])
    rejected(name, lambda: None, lambda: None, lambda: equipped_observation(observation))

# A rejected complete-pose attempt must restore the native arm, not leave the
# model in the extreme pose. No keys or constraints are edited by this callback.
before = p.matrix_basis.copy()
rejected('pre-key transaction rejects abrupt arm and restores pose', lambda: None, lambda: None,
         lambda: guard.attempt_pose(lambda: setattr(p, 'rotation_euler', new),
                                   lambda: {'l': copy.deepcopy(arm), 'r': copy.deepcopy(arm)},
                                   guard.pose(), .25))
assert max(abs(a-b) for a,b in zip(before.to_quaternion(), p.matrix_basis.to_quaternion())) < 1e-6
guard.structural()

# Repeated rejected proposals used to accumulate float32 scale drift through
# matrix decomposition. Exact channel rollback must preserve the fixed scale,
# location and Euler values across a long fitting/rejection sequence.
original_channels = (tuple(p.location), tuple(p.scale), tuple(p.rotation_euler))
def reject_equipment_for_rollback():
    raise MotionRejected('synthetic equipment rejection for exact rollback')
for trial in range(128):
    try:
        guard.attempt_pose(lambda: setattr(p.rotation_euler, 'x', original_channels[2][0] + .02),
                           reject_equipment_for_rollback, guard.pose(), .25)
    except MotionRejected:
        pass
    else:
        raise AssertionError('Synthetic rejected pose was accepted')
    assert (tuple(p.location), tuple(p.scale), tuple(p.rotation_euler)) == original_channels
    guard.structural()
rows.append({'name': '128 repeated rejection rollbacks preserve exact authored channels', 'passed': True})

# Real saved failures must still be rejected, not renamed into approval.
r15 = ROOT.parent / 'strike_r15'
actual = json.loads((r15/'refined_motion_verification.json').read_text())
upper = json.loads((r15/'upper_arm_audit.json').read_text())
assert not actual['passed_measured_subset'] and any('31.0 upperarm_r' in f for f in actual['failures'])
assert upper['baseline']['arms']['l']['distal'] == 44
assert sha(bpy.data.filepath) == expected
report = {'source_sha256': expected, 'source_unchanged': True, 'saved_scene': None,
          'native_profile_sha256': sha(ROOT/'native_profile.json'),
          'passed_tests': len(rows), 'tests': rows,
          'real_rejected_r15': actual['failures'], 'real_source_upper_arm_intersections': upper['baseline'],
          'scope': 'Lord authoring guard regressions, no motion or game deployment. Structural baseline only; contact inputs synthetic. Existing draft and its starting armor fit remain rejected.'}
(ROOT/'verification.json').write_text(json.dumps(report, indent=2))
print('## Lord safety guard tests:', len(rows), 'passed; source unchanged; no candidate animation approved', flush=True)
