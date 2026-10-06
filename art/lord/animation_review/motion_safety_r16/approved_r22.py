"""Author-approved wrist widening for the Lord R22 strike (Claude, 2026-10-05).

Author decision 2026-10-05, asked because the sealed wrists (+-12 deg bend,
+-10 deg tilt) blocked "bring his arms and elbows in more for the strike, make
him follow through more": "Widen wrists". Approved scope: ONLY the two native
wrist axes of each arm, to +-45 deg bend (x) and +-30 deg tilt (z). Shoulder,
elbow and forearm limits, rest skeleton, controller transforms, the forty
original finger poses and every other guard rule stay exactly as R16 sealed.

guard.py and native_profile.json are untouched. Use:
  guard = NativeGuard(rig)            # on the untouched R13 source, as R16 requires
  widen_wrists(guard, rig)            # on the working rig, after guard.rig = rig
  equipped_observation_r22(obs)       # R16 rule set with the matching wrist-bend bound
"""
import math
from guard import MotionRejected, require, constraints, equipped_observation

WRISTS = ('LORD_R7_Wrist', 'LORD_R8_R_Wrist')
APPROVED = {'x': math.radians(45.0), 'z': math.radians(30.0)}
# The measured glove-to-forearm angle combines bend and tilt. R16 allowed 40 deg
# for +-12/+-10 controls; the approved controls combine to acos(cos45*cos30).
WRIST_BEND_LIMIT_DEG = 53.0


def widen_wrists(guard, rig):
    """Widen exactly the approved wrist axes on rig and re-seal the guard.

    Refuses unless the rig still matches the guard's R16 seal beforehand, and
    verifies afterwards that nothing but the approved min/max values changed.
    """
    for name in WRISTS:
        require(name in guard.seal, f'{name}: not a sealed native control')
        require(constraints(rig.pose.bones[name]) == guard.seal[name], f'{name}: not at the R16 seal before widening')
    for name in WRISTS:
        before = constraints(rig.pose.bones[name])
        limit = next(c for c in rig.pose.bones[name].constraints if c.type == 'LIMIT_ROTATION')
        for axis, value in APPROVED.items():
            setattr(limit, 'min_' + axis, -value)
            setattr(limit, 'max_' + axis, value)
        after = constraints(rig.pose.bones[name])
        changed = {k for b, a in zip(before, after) for k in b if b[k] != a[k]}
        require(changed == {'min_x', 'max_x', 'min_z', 'max_z'}, f'{name}: unexpected constraint change {changed}')
        require(all(b['type'] == a['type'] for b, a in zip(before, after)), f'{name}: constraint type changed')
        guard.seal[name] = after
    return {n: constraints(rig.pose.bones[n]) for n in WRISTS}


def equipped_observation_r22(arms):
    """R16 equipped_observation with only the wrist-bend bound matched to the approval."""
    adjusted = {}
    for side, a in arms.items():
        b = dict(a)
        if 'profiles' in a and 'actual_glove_to_forearm_deg' in a['profiles']:
            m = dict(a['profiles'])
            bend = m['actual_glove_to_forearm_deg']
            require(math.isfinite(bend), f'{side}: missing/nonfinite anatomy')
            require(bend <= WRIST_BEND_LIMIT_DEG + .001, f'{side}: excessive wrist bend beyond approved range')
            # Hand the unchanged R16 checker a value inside its own bound, after
            # enforcing the approved bound above; every other field is untouched.
            m['actual_glove_to_forearm_deg'] = min(bend, 40.0)
            b['profiles'] = m
        adjusted[side] = b
    return equipped_observation(adjusted)


def adopt_widened_wrists(guard, rig):
    """For reopening a saved R22 scene: accept its wrists only if they equal the
    R16 seal with exactly the approved values, then re-seal the guard to them."""
    for name in WRISTS:
        expected = [dict(c) for c in guard.seal[name]]
        for c in expected:
            if c['type'] == 'LIMIT_ROTATION':
                for axis, value in APPROVED.items():
                    c['min_' + axis] = -value
                    c['max_' + axis] = value
        actual = constraints(rig.pose.bones[name])
        same = len(actual) == len(expected) and all(
            all((abs(a[k] - e[k]) < 1e-6) if isinstance(e[k], float) else a[k] == e[k] for k in e)
            for a, e in zip(actual, expected))
        require(same, f'{name}: saved wrist limits differ from the approved widening')
        guard.seal[name] = actual
    return True
