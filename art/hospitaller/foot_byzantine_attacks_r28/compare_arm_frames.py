"""Evaluate rest-aware arm mappings against actual saved source frames."""
import json
import math
from pathlib import Path

from mathutils import Matrix, Vector, Quaternion

ROOT = Path('D:/SHCDE_Art_Review/hospitaller-foot-byzantine-r28-20261015')
s = json.loads((ROOT / 'donor_overhead.json').read_text())
t = json.loads((ROOT / 'target.json').read_text())
P = 'mixamorig:'
M = lambda x: Matrix(x)
def frame(n, u):
    return Matrix((n, u, n.cross(u))).transposed()

rest = {n: M(v['rest']) for n, v in t['bones'].items()}
tw = {n: M(v) for n, v in t['rows'][0]['bones'].items()}
u = (rest[P+'RightForeArm'].translation - rest[P+'RightArm'].translation).normalized()
v = (rest[P+'RightHand'].translation - rest[P+'RightForeArm'].translation).normalized()
calibration = frame(u.cross(v).normalized(), u).inverted() @ rest[P+'RightArm'].to_3x3()
local_rest = (rest[P+'RightShoulder'].inverted() @ rest[P+'RightArm']).to_quaternion()
source0 = {n: M(v) for n, v in s['rows'][0]['bones'].items()}
target_parent0 = tw[P+'RightShoulder'].to_quaternion()
target_arm0 = target_parent0.inverted() @ tw[P+'RightArm'].to_quaternion()
source_parent0 = source0['clavicle_r'].to_quaternion()
rows = []
for r in s['rows']:
    b = {n: M(v) for n, v in r['bones'].items()}
    parent = b['clavicle_r'].to_quaternion() @ source_parent0.inverted() @ target_parent0
    up = (b['lowerarm_r'].translation - b['upperarm_r'].translation).normalized()
    lo = (b['hand_r'].translation - b['lowerarm_r'].translation).normalized()
    n = up.cross(lo).normalized()
    q = (frame(n, up) @ calibration).to_quaternion()
    local = (parent @ local_rest).inverted() @ q
    native_twist = math.degrees(local.to_swing_twist('Y')[1])
    rows.append(dict(frame=r['frame'], absolute_twist=native_twist,
        native_quaternion=list(local), desired_world=list(q)))
out = dict(target_ready_twist=math.degrees(M(t['rows'][0]['basis'][P+'RightArm']).to_quaternion().to_swing_twist('Y')[1]),
    maximum_absolute_twist=max(abs(r['absolute_twist']) for r in rows), rows=rows)
(ROOT / 'arm_comparison.json').write_text(json.dumps(out, indent=2) + '\n')
print('FRAME COMPARISON', out['target_ready_twist'], out['maximum_absolute_twist'])
print([(r['frame'], r['absolute_twist']) for r in rows[::16]])
