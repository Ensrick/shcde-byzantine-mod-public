"""Prepare fresh complete V2, retaining the closed bounded V1 evidence."""
from pathlib import Path
own=Path(__file__).resolve().parent
s=(own/'plan_death_v1.py').read_text()
s=s.replace("from arm_model import ArmModel,fit", "from arm_model import ArmModel\nfrom death_batch_v2 import DeathBatch,fit_batch")
s=s.replace("out=WORK/'complete_plan_v1'", "out=WORK/'complete_plan_v2'")
start=s.index("        def residual(theta):")
end=s.index("        if t>=132",start)
s=s[:start]+"        def residual(theta):\n            return batch.residual(theta[None],i,seed)[0]\n"+s[end:]
s=s.replace("rows=[];control_rows=[];mace_rows=[]", "batch=DeathBatch(model,relative,z['chest']@model.attachment,palm_targets,direction_targets)\nrows=[];control_rows=[];mace_rows=[]")
s=s.replace("theta,cost=fit(residual,seed,model.lo,model.hi,iterations=100)", "theta,cost,iterations=fit_batch(lambda values:batch.residual(values,i,seed),seed,model.lo,model.hi,iterations=100)")
s=s.replace("record.write(json.dumps(row,allow_nan=False)+'\\n');record.flush()", "checkpoint={**row,'controls':theta.tolist(),'desired_mace_world':weapon.tolist()}\n        record.write(json.dumps(checkpoint,allow_nan=False)+'\\n');record.flush()")
s=s.replace("palm guidance yields to source limb directions24..42 left and24..36 right", "Released palm position guidance yields to source limb directions24..36; no incompatible old wrist rotation objective after left release21")
s=s.replace(".1parameterregularization", "5parameterregularization")
s=s.replace("Left old wrist-end gesture adapts to whole-chain retreat21..24", "Left old wrist-end gesture adapts to whole-chain position retreat21..24")
s=s.replace("full accepted", "full accepted")
(own/'plan_death_v2.py').write_text(s,encoding='utf-8')
