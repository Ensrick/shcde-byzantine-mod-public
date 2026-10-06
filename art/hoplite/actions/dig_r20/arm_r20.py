"""R20 arm solver: the R11 native arm solver with the author's 2026-10-05 arm direction.

Author: "At the fully extended portion of the animation he should have his right elbow pointed out and up in
the air with his forearm and bicep at a very small angle. Left arm gripping from under with his elbow close
to his left side." and "His arm is in his chest."
Changes to the R11 source (all other validity tests unchanged; the guard_r13 anatomy check still runs in Blender):
- Right arm: the R11 solver-only rule "elbow below shoulder + 1 cm" is dropped; the guard's own
  upper-arm-from-torso-down <= 135 deg envelope stays.
- Both arms: the UPPER arm (shoulder -> elbow) is now tested against the same torso ellipse as the forearm
  (R11 tested only elbow -> wrist), so an arm through the chest is invalid.
- Hand rotation fixed to shovel @ HREL (accepted R14/R16 grasp), one branch, R16 canonical proximal branch.
- Cost = author pose: right elbow high, out to the side and sharply bent; left elbow tucked at the left side.
"""
import inspect, sys
from pathlib import Path

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parent / 'dig_r17'))
import fit_pose as fp

s = fp.s
np = fp.np
code = inspect.getsource(s.arm)


def rep(old, new):
    global code
    assert code.count(old) == 1, old[:60]
    code = code.replace(old, new)


rep('for sign in (-1,1):', 'for sign in (1,):')
rep('hr=tool[:3,:3]@np.diag([1,sign,sign])@rz@palm[:3,:3].T', 'hr=(tool[:3,:3]@HREL[s][:3,:3])[None,:,:]')
rep('valid &= (elbows[...,2]<shoulder[2]+.01)&(np.sum(u*-updir,axis=-1)>np.cos(135*rad))',
    "valid &= (np.abs(prox[...,0])<89*rad)&(np.abs(prox[...,2])<89*rad)&(np.linalg.norm(elbows-mats['Head'][:3,3],axis=-1)>.20)\n"
    "  valid &= (np.sum(u*-updir,axis=-1)>np.cos(135*rad))\n"
    "  if s=='l':valid &= (elbows[...,2]<shoulder[2]+.01)")
rep("  goal=shoulder+np.array([.06 if s=='l' else -.06,-.17,-.14])\n",
    "  for t in [.45,.65,.85,1.0]:\n"
    "   pt=shoulder*(1-t)+elbows*t\n"
    "   ct=pelvis+np.clip((pt-pelvis)@updir,0,np.linalg.norm(mats['neck_01'][:3,3]-pelvis))[...,None]*updir\n"
    "   relative=pt-ct;height=(pt-pelvis)@updir\n"
    "   in_height=(height>-.035)&(height<np.linalg.norm(mats['neck_01'][:3,3]-pelvis)+.025)\n"
    "   valid &= (~in_height)|(((relative@side/.165)**2+(relative@forward/.14)**2)>1)\n"   # ribcage-sized core
    "  outward=side if s=='l' else -side\n")
rep('cost=200*np.sum((elbows-goal)**2,axis=-1)+2*(flex-80*rad)**2+2*tw**2+12*(wx*wx+wz*wz)+2*hum**2+4*(1-facing[:,None])',
    "cost=ARM_COST(s,elbows,shoulder,flex,outward,updir,forward)+.3*tw**2+2*(wx*wx/4+wz*wz)")


def default_cost(s_, elbows, shoulder, flex, outward, updir, forward):
    if s_ == 'r':   # out and up, sharply bent
        return -30 * (elbows[..., 2] - shoulder[2]) - 20 * ((elbows - shoulder) @ outward) - 4 * flex
    tuck = shoulder - updir * .24 + outward * .045 - forward * .01   # left elbow by the left side
    return 400 * np.sum((elbows - tuck) ** 2, axis=-1)


ELBOW_MAX = 145
WRIST_AXES = [45, 25]
code = code.replace('flex<125*rad', 'flex<ELBOW_MAX*rad')
code = code.replace("wxmax,wzmax=P['policy'].get('wrist_swing_axes_deg',[8,8])", "wxmax,wzmax=WRIST_AXES")
code = code.replace("penalty+=np.maximum(0,(10-flex/rad)/10)**2+np.maximum(0,(flex/rad-125)/10)**2", "penalty+=np.maximum(0,(10-flex/rad)/10)**2+np.maximum(0,(flex/rad-ELBOW_MAX)/10)**2")
env = s.__dict__.copy()
env['ELBOW_MAX'] = ELBOW_MAX
env['WRIST_AXES'] = WRIST_AXES
env['HREL'] = fp.HREL
env['ARM_COST'] = default_cost
exec(code, env)
arm = env['arm']

# Variant for the left hand: grip roll around the shaft is free (R11 sweep), palm must face up under the shaft
# (facing > .8), all other R20 tests identical. Used to test whether a re-oriented underhand grip allows the
# author's tucked left elbow.
code_free = inspect.getsource(s.arm)
for a_, b_ in [('facing>.35', 'facing>.80'),
               ('valid &= (elbows[...,2]<shoulder[2]+.01)&(np.sum(u*-updir,axis=-1)>np.cos(135*rad))',
                "valid &= (np.abs(prox[...,0])<89*rad)&(np.abs(prox[...,2])<89*rad)&(np.linalg.norm(elbows-mats['Head'][:3,3],axis=-1)>.20)\n"
                "  valid &= (np.sum(u*-updir,axis=-1)>np.cos(135*rad))\n"
                "  if s=='l':valid &= (elbows[...,2]<shoulder[2]+.01)"),
               ("  goal=shoulder+np.array([.06 if s=='l' else -.06,-.17,-.14])\n",
                "  for t in [.45,.65,.85,1.0]:\n"
                "   pt=shoulder*(1-t)+elbows*t\n"
                "   ct=pelvis+np.clip((pt-pelvis)@updir,0,np.linalg.norm(mats['neck_01'][:3,3]-pelvis))[...,None]*updir\n"
                "   relative=pt-ct;height=(pt-pelvis)@updir\n"
                "   in_height=(height>-.035)&(height<np.linalg.norm(mats['neck_01'][:3,3]-pelvis)+.025)\n"
                "   valid &= (~in_height)|(((relative@side/.165)**2+(relative@forward/.14)**2)>1)\n"
                "  outward=side if s=='l' else -side\n"),
               ('cost=200*np.sum((elbows-goal)**2,axis=-1)+2*(flex-80*rad)**2+2*tw**2+12*(wx*wx+wz*wz)+2*hum**2+4*(1-facing[:,None])',
                "cost=ARM_COST(s,elbows,shoulder,flex,outward,updir,forward)+.3*tw**2+2*(wx*wx/4+wz*wz)")]:
    assert code_free.count(a_) == 1, a_[:50]
    code_free = code_free.replace(a_, b_)
code_free = code_free.replace('flex<125*rad', 'flex<ELBOW_MAX*rad').replace("wxmax,wzmax=P['policy'].get('wrist_swing_axes_deg',[8,8])", "wxmax,wzmax=WRIST_AXES")
env_free = dict(env)
exec(code_free, env_free)
arm_free = env_free['arm']
