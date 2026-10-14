"""Verified exact batching with scalar readback; preserve earlier recipes."""
import ast,hashlib,json
from pathlib import Path
OWN=Path(__file__).resolve().parent
SOURCE=OWN/'plan_attack_curve_v2.py'
EXPECTED='a5d6372ab5cc7330a3e54b054fa08bcb8b4ce19fbb0aaa26aad33ca05a05ae9f'
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==EXPECTED
text=SOURCE.read_text()
def replace(old,new):
 global text
 assert text.count(old)==1,old
 text=text.replace(old,new)
replace("'existing_actions/reachable_'+ACTION+'_v2'","'existing_actions/reachable_'+ACTION+'_v3'")
replace('from arm_model import ArmModel\n','from arm_model import ArmModel\nfrom attack_batch import AttackBatch\n')
replace('def residual(x):\n','def residual_scalar(x):\n')
needle='initial_cost=float(np.dot(residual(coef.reshape(-1)),residual(coef.reshape(-1))));'
new="""batch_evaluator=AttackBatch(m,worlds,grasp,spacing,mount,headlocal,buttlocal,slide)
def residual(x):
 global calls,best_cost,best_coefficients
 c=fixed.copy();c[free]=x.reshape(len(free),P);controls=B@c
 out=np.r_[batch_evaluator.residual_rows(controls,goals,rotgoals,spacegoals,native_length,initial).reshape(-1),(3*np.diff(c,n=2,axis=0)).reshape(-1)]
 calls+=1;cost=float(out@out)
 if np.isfinite(cost) and cost<best_cost:best_cost=cost;best_coefficients=c.copy()
 if calls%150==0:
  snapshot=dict(status='UNQUALIFIED numeric iterate only; not a native action or accepted curve',function_calls=calls,elapsed_seconds=time.monotonic()-started,cost=best_cost,coefficient_controls=best_coefficients.tolist(),sample_count=N,source_action_sha256=meta['sha256'],limits_unchanged=True)
  temporary=OWN/'ITERATE.tmp';temporary.write_text(json.dumps(snapshot,indent=2)+'\\n',encoding='utf-8');temporary.replace(OWN/'ITERATE.json')
  print('GLOBAL_BATCH',calls,'seconds',round(time.monotonic()-started,1),'cost',round(cost,3),flush=True)
 return out
probe=coef.reshape(-1);scalar_probe=residual_scalar(probe);batch_probe=residual(probe);residual_error=float(np.max(abs(scalar_probe-batch_probe)))
assert residual_error<1e-9,('Complete action scalar/batch residual differs',residual_error)
(OWN/'RESIDUAL_READBACK.json').write_text(json.dumps(dict(status='PASS initial complete action scalar/batch residual law only',sample_count=N,channels_per_phase=37,max_component_error=residual_error,scalar_authority_sha256=sha(Path(__import__('arm_model').__file__)),batch_FK_sha256=sha(Path(__import__('batched_fk').__file__)),batch_residual_sha256=sha(Path(__import__('attack_batch').__file__))),indent=2)+'\\n',encoding='utf-8')
initial_cost=float(batch_probe@batch_probe);"""
replace(needle,new)
replace("Path(__import__('arm_model').__file__),Path(meta['samples_file'])]","Path(__import__('arm_model').__file__),Path(__import__('batched_fk').__file__),Path(__import__('attack_batch').__file__),Path(meta['samples_file'])]")
replace("action=ACTION, derivative_v2_changes=","action=ACTION, derivative_v3_changes='Exact batched37-channel law verified before solve; original scalar FK used for every final output pose; same45 outer/60 inner bounds and checkpoints', derivative_v2_changes=")
ast.parse(text)
output=OWN/'plan_attack_curve_v3.py';assert not output.exists()
output.write_text(text,encoding='utf-8')
(OWN/'CURVE_DERIVATION_V3.json').write_text(json.dumps(dict(source_recipe=str(SOURCE),source_recipe_sha256=EXPECTED,derivative_recipe=str(output),derivative_recipe_sha256=hashlib.sha256(output.read_bytes()).hexdigest(),batching_proof='D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/BATCHED_RESIDUAL_PROOF.json',changes=['Replace optimizer phase loop with proven exact batched law','Require complete action scalar/batch equivalence before solve','Keep original scalar FK/equations for every final emitted pose','FreshV3 directory and helper hashes'],unchanged='Every original source target, residual weight, native bound, protected body/fist,45 outer/60 inner iteration bounds and checkpoint. No frozen V7/V8 changes or native/visual acceptance claim.'),indent=2)+'\n',encoding='utf-8')
print(str(output))
