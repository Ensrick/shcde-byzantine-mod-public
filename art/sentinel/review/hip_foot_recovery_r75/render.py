"""R75: support transfer, then coupled hip/front-foot turn. R74 preserved."""
from pathlib import Path
import runpy
HERE=Path(__file__).resolve().parent
code=runpy.run_path(str(HERE.parent/'planted_recovery_r74/render.py'),run_name='r75_parent')['code']
code=code.replace('step_start=release+.20','step_start=release+.04')
code=code.replace("'foot_step_start_s':release+.20,'right_step_end_fraction':.82", "'foot_step_start_s':release+.04,'right_step_end_fraction':.62,'hip_rotation_progress':'same smooth(left_u) as left ankle'")
code=code.replace("right_u=max(0.,min(1.,u/.82));left_u=max(0.,min(1.,(u-.82)/.18))", "right_u=max(0.,min(1.,u/.62));left_u=max(0.,min(1.,(u-.62)/.38))")
old="""            hip=blend(support.m['pelvis'],self.idle['pose'].m['pelvis'],smooth(u))
            pose.set('pelvis',hip)"""
new="""            # Shift weight during the rear step, but do not rotate the hips
            # against a fixed front foot. The front-foot lift and pelvic turn
            # share one progress curve after the rear support has landed.
            hip=blend(support.m['pelvis'],self.idle['pose'].m['pelvis'],smooth(left_u))
            hip.translation=support.m['pelvis'].translation.lerp(self.idle['pose'].m['pelvis'].translation,smooth(u))
            pose.set('pelvis',hip)"""
assert code.count(old)==1
code=code.replace(old,new)
if __name__=='__main__':exec(compile(code,str(HERE/'render.py'),'exec'),{'__file__':str(HERE/'render.py'),'__name__':'__main__'})
