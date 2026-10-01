"""Bounded bow-hand translation; existing arm solver and grip follow as one chain."""
from mathutils import Vector
import build_mounted as bm

OFFSET = Vector((.16, -.12, 0))
_bow = bm.Rider.riding_bow

def bow_with_space(self, S, absorb=0):
    result = _bow(self, S, absorb)
    result.translation += S.to_3x3() @ OFFSET
    return result

bm.Rider.riding_bow = bow_with_space

def calibrate(stage):
    import build_idle_death as bid
    tilt, yaw, up, fwd = stage.rider.hold
    best = []
    for candidate_tilt in (75, 60, 45, 30, 15, 0):
      stage.rider.hold = (candidate_tilt, yaw, up, fwd)
      probes = bid.idle_frames(stage)
      for swivel in range(-180, 181, 5):
        solved = [stage.seated(f['S'], f['hp'], swivel_l=swivel) for f in probes]
        reps = [x[1]['arm_l'] for x in solved]
        inward = max(max(0, (f['S'].inverted() @ p.head('upperarm_l')).x - .025 -
                           (f['S'].inverted() @ p.head('lowerarm_l')).x)
                     for f, (p, _r, _b) in zip(probes, solved))
        best.append((max(r['short_mm'] for r in reps) + inward * 1000,
                     max(r['wrist_deg'] for r in reps), abs(candidate_tilt - tilt),
                     abs(swivel - stage.rider.swivel_l), swivel, candidate_tilt))
    best.sort()
    stage.rider.swivel_l = best[0][-2]
    stage.rider.hold = (best[0][-1], yaw, up, fwd)
    print('## bow-arm calibration (short mm, max wrist deg, swivel)', best[0], flush=True)
    p = stage.seated(probes[0]['S'], probes[0]['hp'])[0]
    print('## shoulder elbow wrist', [tuple(p.head(n)) for n in ('upperarm_l','lowerarm_l','hand_l')], flush=True)
