"""Layer quiet CC0 breathing onto the approved downward carry, without altering it."""
import bpy, sys, json, inspect, textwrap, hashlib
from pathlib import Path
from mathutils import Vector, Quaternion

HERE = Path(__file__).resolve().parent
UNIT = HERE.parent.parent
ART = UNIT.parent
sys.path[:0] = [str(ART/'tools'), str(ART/'hoplite/actions')]
import b1_common as b1, anim_cookbook as ac

ctx = b1.Ctx()
rig = ctx.rig
ac.play(rig, bpy.data.actions['FS_Closer_Chest_Carry_R10'])
ctx.scene.frame_set(1)
base = b1.capture(rig)
weights = {'core': .35, 'spine': .45, 'neck': .45, 'legs': .2,
           'arm_l': 0., 'arm_r': 0.}
a, first, last = ctx.retarget('UAL2', 'Idle_Lantern_Loop')
raw = b1.sample(ctx, a, range(first, last+1))
ref = raw[b1.closest_to_mean(raw)]
poses = []
for i in range(81):
    d = b1.interp(raw, (last-first)*i/80)
    poses.append(b1.layer(d, ref, {k:q for k,(q,l) in base.items()}, weights,
                          {k:l for k,(q,l) in base.items()}))

# Copy endpoints before correcting the seam; never use a mutating last pose.
start = {k:(q.copy(),l.copy()) for k,(q,l) in poses[0].items()}
end = {k:(q.copy(),l.copy()) for k,(q,l) in poses[-1].items()}
for i,p in enumerate(poses):
    u = i/80
    u = u*u*(3-2*u)
    for k,(q,l) in list(p.items()):
        dq = end[k][0].rotation_difference(start[k][0])
        p[k] = (q @ Quaternion().slerp(dq,u), l+(start[k][1]-end[k][1])*u)

# Calibrate the actual carry stance, rather than borrowing the firing pose drop.
b1.apply_pose(ctx, poses[0])
before = {s:b1.sole_min(ctx,s) for s in 'lr'}
dz = b1.GROUND_Z + .003 - min(before.values())
poses = b1.calibrate(ctx, poses, dz)
b1.apply_pose(ctx, poses[0])
anchors = {s:tuple(rig.matrix_world @ rig.pose.bones['foot_'+s].head) for s in 'lr'}
poles = {}
for s in 'lr':
    th,ca,fo = (rig.pose.bones[k] for k in b1.LEGS[s])
    u = (fo.head-th.head).normalized()
    v = ca.head-th.head
    v -= u*v.dot(u)
    assert v.length > .001
    poles[s] = v.normalized()
source = textwrap.dedent(inspect.getsource(b1.solve_limb)).replace(
    'bend = (mid - root) - u * (mid - root).dot(u)',
    'bend = Vector(bend_hint) - u * Vector(bend_hint).dot(u)')
ns = dict(b1.__dict__)
exec(source, ns)
stable = ns['solve_limb']
b1.solve_leg = lambda ctx,s,target,rotation,bend_hint=None: stable(
    ctx,b1.LEGS[s],target,rotation,poles[s])
poses, feet = b1.lock_feet(ctx,poses,cyclic=False,pins=anchors,
                          plant_height=1.,plant_speed=1.,ease=3)
# A small uniform clearance protects the interpolated sole surface.
poses = b1.calibrate(ctx,poses,.002)
poses[-1] = {k:(q.copy(),l.copy()) for k,(q,l) in poses[0].items()}
result = {'library':'UAL2','clip':'Idle_Lantern_Loop','source_range':[first,last],
          'license':'CC0','seconds':5.,'weights':weights,
          'posture':'FS_Closer_Chest_Carry_R10; no firing-posture blend',
          'ground':{'first_sole_world_z':before,'calibration_dz':dz,
                    'post_lock_clearance':.002},'feet':feet,
          'poses':[{k:[list(q),list(l)] for k,(q,l) in p.items()} for p in poses]}
(HERE/'body.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print('DOWNWARD BODY PREPARED',first,last,'ground_dz',dz,flush=True)
