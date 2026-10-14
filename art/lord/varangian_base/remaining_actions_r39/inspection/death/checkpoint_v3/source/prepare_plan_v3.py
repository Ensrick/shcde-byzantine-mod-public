"""Freeze fresh released-arm continuation; keep complete V2 and held prefix."""
from pathlib import Path
own=Path(__file__).resolve().parent
s=(own/'plan_death_v2.py').read_text()
s=s.replace("out=WORK/'complete_plan_v2'", "out=WORK/'complete_plan_v3'")
s=s.replace("rows=[];control_rows=[];mace_rows=[]", "prefix=np.load(WORK/'complete_plan_v2/PLAN.npz',allow_pickle=False)\nassert sha(WORK/'complete_plan_v2/PLAN.npz')=='4590ac70a259ea6bdd1387aab3f2a49619487ad6b2f357b8297c8876ced8c967'\nrows=[];control_rows=[];mace_rows=[]")
s=s.replace("        if t>=132 and frozen is not None:", "        if t<=21:\n            theta=prefix['controls'][i].copy();cost=float(residual(theta)@residual(theta));reused=False\n        elif t>=132 and frozen is not None:")
s=s.replace("theta,cost,iterations=fit_batch(lambda values:batch.residual(values,i,seed),seed,model.lo,model.hi,iterations=100)", "continuation=np.radians(2.5)\n            step_lo=np.maximum(model.lo,seed-continuation);step_hi=np.minimum(model.hi,seed+continuation)\n            theta,cost,iterations=fit_batch(lambda values:batch.residual(values,i,seed),seed,step_lo,step_hi,iterations=60)")
s=s.replace("original_limits_fists_neutral_wrists_not_changed=True,", "original_limits_fists_neutral_wrists_not_changed=True,released_temporal_continuation_max_control_step_deg=2.5,prefix_source_npz_sha256='4590ac70a259ea6bdd1387aab3f2a49619487ad6b2f357b8297c8876ced8c967',")
s=s.replace("        assert np.all(theta>=model.lo)", "        if t>21:assert np.max(abs(theta-previous))<=np.radians(2.5)+1e-12,('Temporal released control step',float(t))\n        assert np.all(theta>=model.lo)")
s=s.replace("all325source phase", "all325source phase; released controls additionally limited to2.5degreesperhalfphase")
(own/'plan_death_v3.py').write_text(s,encoding='utf-8')
